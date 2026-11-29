"""Data citations resource: the beta ``/beta/datacitations`` route.

The route lives beside the ``/v1`` API (``https://api.crossref.org/beta/
datacitations``), runs in its own ``datacitations`` pool (3 requests per
second, 3 concurrent on 2026-11-28), and pages by a 0-based ``page`` number:
``message.next-page`` holds the next page number, or ``null`` after the last
page. Crossref marks the route as beta, so its contents and output format
may change.
"""

from collections.abc import AsyncIterator, Callable
from typing import Any

import httpx

from bibliofabric import (
    BaseApiClient,
    OnError,
    Page,
    attached_request,
    validate_model,
)
from bibliofabric._async._concurrency import maybe_await
from bibliofabric.exceptions import APIError, ConfigurationError, ValidationError
from bibliofabric.ids import normalize_doi

from ..models import DataCitation

#: Path of the route, relative to the API origin (not to ``/v1``).
DATACITATIONS_PATH = "/beta/datacitations"

#: Largest ``rows`` value the route accepts; above it the route answers 400.
DATACITATIONS_MAX_ROWS = 1000

_VALID_ON_ERROR = frozenset({"raise", "skip"})


def _check_on_error(on_error: OnError) -> None:
    """Reject ``on_error`` values the core resource clients also reject."""
    if on_error not in _VALID_ON_ERROR:
        raise ConfigurationError(
            f"on_error must be 'raise' or 'skip', got {on_error!r}."
        )


def _check_page_size(page_size: int) -> None:
    """Reject page sizes outside the route's ``rows`` cap."""
    if isinstance(page_size, bool) or not 1 <= page_size <= DATACITATIONS_MAX_ROWS:
        raise ConfigurationError(
            f"page_size must be between 1 and {DATACITATIONS_MAX_ROWS}, "
            f"got {page_size!r}."
        )


def _start_page(cursor: int | str | None) -> int:
    """Return the 0-based page number ``cursor`` names."""
    if cursor is None:
        return 0
    if isinstance(cursor, bool):
        raise ConfigurationError(f"cursor must be a page number, got {cursor!r}.")
    if isinstance(cursor, int):
        page = cursor
    elif isinstance(cursor, str) and cursor.isdecimal():
        page = int(cursor)
    else:
        raise ConfigurationError(f"cursor must be a page number, got {cursor!r}.")
    if page < 0:
        raise ConfigurationError(f"page is 0-based and must be >= 0, got {cursor!r}.")
    return page


def _envelope_int(
    message: dict[str, Any], key: str, response: httpx.Response
) -> int | None:
    """Read an integer field of ``message``.

    The beta route has sent booleans and non-numeric strings in its envelope;
    anything that is not an ``int`` or a digit string raises
    :class:`bibliofabric.APIError` with the response attached instead of
    coercing the value.
    """
    value = message.get(key)
    if value is None:
        return None
    is_int = isinstance(value, int) and not isinstance(value, bool)
    is_digit_str = isinstance(value, str) and value.isdecimal()
    if not (is_int or is_digit_str):
        raise APIError(
            f"Crossref /beta/datacitations sent a non-integer {key!r}: {value!r}.",
            body=message,
            request=attached_request(response),
            response=response,
        )
    return int(value)


class DataCitationsResource:
    """Typed client for the Crossref Data Citations API (beta).

    Every filter is optional and the filters combine with AND:
    ``subject_id`` (DOI of the citing work), ``object_id`` (DOI of the cited
    dataset or software), ``member_id`` (Crossref member of the citing
    work), ``relation`` (for example ``references``), and
    ``from_created_date`` / ``until_created_date`` (when Crossref added the
    relationship; ``2025``, ``2025-01``, ``2025-01-01``, or
    ``2025-01-01T12:00``).
    """

    def __init__(self, client: BaseApiClient) -> None:
        self._client = client
        # Resolve the route against the base URL's parent directory so it
        # stays beside the version segment (``/v1``) and a custom ``base_url``
        # path prefix (``https://mirror.example.org/crossref/v1``) survives.
        self._url = str(httpx.URL(client.base_url).join(DATACITATIONS_PATH.lstrip("/")))

    async def search(
        self,
        *,
        subject_id: str | None = None,
        object_id: str | None = None,
        member_id: str | int | None = None,
        relation: str | None = None,
        from_created_date: str | None = None,
        until_created_date: str | None = None,
        page_size: int | None = None,
        page: int | None = None,
    ) -> Page[DataCitation]:
        """Return one page of data citations.

        ``page`` is 0-based. ``page.next_cursor`` holds the next page number
        as a string, or ``None`` after the last page; ``page.total`` is the
        number of matching relationships.
        """
        params = _params(
            subject_id=subject_id,
            object_id=object_id,
            member_id=member_id,
            relation=relation,
            from_created_date=from_created_date,
            until_created_date=until_created_date,
            rows=page_size,
            page=page,
        )
        message, response = await self._fetch(params)
        request = attached_request(response)
        results = [
            validate_model(DataCitation, item, request=request, response=response)
            for item in message.get("items") or []
        ]
        next_page = _envelope_int(message, "next-page", response)
        meta = {key: value for key, value in message.items() if key != "items"}
        return Page(
            results=results,
            total=_envelope_int(message, "total-results", response),
            next_cursor=str(next_page) if next_page is not None else None,
            page=page if page is not None else 0,
            meta=meta,
        )

    def iterate(
        self,
        *,
        subject_id: str | None = None,
        object_id: str | None = None,
        member_id: str | int | None = None,
        relation: str | None = None,
        from_created_date: str | None = None,
        until_created_date: str | None = None,
        page_size: int = DATACITATIONS_MAX_ROWS,
        limit: int | None = None,
        cursor: int | str | None = None,
        on_error: OnError = "raise",
        failures: list[tuple[dict[str, Any], Exception]] | None = None,
        on_page: Callable[[int, int | None], Any] | None = None,
    ) -> AsyncIterator[DataCitation]:
        """Yield every matching data citation, following ``next-page``.

        Arguments are checked before the first request: ``page_size`` must
        sit within the route's 1..1000 ``rows`` cap, ``limit`` must be
        non-negative, ``on_error`` must be ``"raise"`` or ``"skip"``, and
        ``cursor`` must be a 0-based page number (``page.next_cursor`` holds
        it as a string). ``on_page(page_number, next_page)`` runs after every
        fetched page and may be async. Iteration stops on an empty page, when
        ``next-page`` is absent, and when ``next-page`` fails to advance past
        the current page, which guards against a beta-route paging loop.
        """
        _check_page_size(page_size)
        _check_on_error(on_error)
        if limit is not None and limit < 0:
            raise ConfigurationError(f"limit must be non-negative, got {limit}.")
        return self._iterate(
            subject_id=subject_id,
            object_id=object_id,
            member_id=member_id,
            relation=relation,
            from_created_date=from_created_date,
            until_created_date=until_created_date,
            page_size=page_size,
            limit=limit,
            start=_start_page(cursor),
            on_error=on_error,
            failures=failures,
            on_page=on_page,
        )

    async def collect(
        self,
        *,
        subject_id: str | None = None,
        object_id: str | None = None,
        member_id: str | int | None = None,
        relation: str | None = None,
        from_created_date: str | None = None,
        until_created_date: str | None = None,
        page_size: int = DATACITATIONS_MAX_ROWS,
        limit: int | None = None,
        cursor: int | str | None = None,
        on_error: OnError = "raise",
        failures: list[tuple[dict[str, Any], Exception]] | None = None,
        on_page: Callable[[int, int | None], Any] | None = None,
    ) -> list[DataCitation]:
        """Collect ``iterate()`` output into a list, optionally bounded."""
        return [
            citation
            async for citation in self.iterate(
                subject_id=subject_id,
                object_id=object_id,
                member_id=member_id,
                relation=relation,
                from_created_date=from_created_date,
                until_created_date=until_created_date,
                page_size=page_size,
                limit=limit,
                cursor=cursor,
                on_error=on_error,
                failures=failures,
                on_page=on_page,
            )
        ]

    async def first(
        self,
        *,
        subject_id: str | None = None,
        object_id: str | None = None,
        member_id: str | int | None = None,
        relation: str | None = None,
        from_created_date: str | None = None,
        until_created_date: str | None = None,
        page_size: int = 1,
        cursor: int | str | None = None,
        on_error: OnError = "raise",
        failures: list[tuple[dict[str, Any], Exception]] | None = None,
    ) -> DataCitation | None:
        """Return the first matching data citation, or ``None`` when there is none."""
        results = await self.collect(
            subject_id=subject_id,
            object_id=object_id,
            member_id=member_id,
            relation=relation,
            from_created_date=from_created_date,
            until_created_date=until_created_date,
            page_size=page_size,
            limit=1,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
        )
        return results[0] if results else None

    async def _iterate(
        self,
        *,
        subject_id: str | None,
        object_id: str | None,
        member_id: str | int | None,
        relation: str | None,
        from_created_date: str | None,
        until_created_date: str | None,
        page_size: int,
        limit: int | None,
        start: int,
        on_error: OnError,
        failures: list[tuple[dict[str, Any], Exception]] | None,
        on_page: Callable[[int, int | None], Any] | None,
    ) -> AsyncIterator[DataCitation]:
        """Walk the pages named by ``next-page`` and yield each citation."""
        if limit == 0:
            return
        page_number = start
        fetched = 0
        while True:
            params = _params(
                subject_id=subject_id,
                object_id=object_id,
                member_id=member_id,
                relation=relation,
                from_created_date=from_created_date,
                until_created_date=until_created_date,
                rows=page_size,
                page=page_number,
            )
            message, response = await self._fetch(params)
            items = message.get("items") or []
            next_page = _envelope_int(message, "next-page", response)
            if next_page is not None and next_page <= page_number:
                # A beta-route bug guard: a next-page that repeats or moves
                # back would loop forever, so treat it as the last page.
                next_page = None
            request = attached_request(response)
            stopped = False
            for item in items:
                entity = self._parse_or_handle(
                    item,
                    on_error=on_error,
                    failures=failures,
                    request=request,
                    response=response,
                )
                if entity is None:
                    continue
                yield entity
                fetched += 1
                if limit is not None and fetched >= limit:
                    stopped = True
                    break
            if on_page is not None:
                await maybe_await(on_page(page_number, next_page))
            if stopped or not items or next_page is None:
                return
            page_number = next_page

    def _parse_or_handle(
        self,
        item: dict[str, Any],
        *,
        on_error: OnError,
        failures: list[tuple[dict[str, Any], Exception]] | None,
        request: httpx.Request | None,
        response: httpx.Response,
    ) -> DataCitation | None:
        """Validate one record; on failure raise, or skip and record it."""
        try:
            return validate_model(
                DataCitation, item, request=request, response=response
            )
        except ValidationError as error:
            if on_error == "skip":
                if failures is not None:
                    failures.append((item, error))
                return None
            raise

    async def _fetch(
        self, params: dict[str, Any]
    ) -> tuple[dict[str, Any], httpx.Response]:
        """Send one request and return the ``message`` object and the response."""
        response = await self._client.request("GET", self._url, params=params)
        body = self._client.parse_json(response)
        message = body.get("message") if isinstance(body, dict) else None
        if not isinstance(message, dict):
            raise APIError(
                "Crossref /beta/datacitations answered without a message object.",
                body=body,
                request=attached_request(response),
                response=response,
            )
        return message, response

    async def count(
        self,
        *,
        subject_id: str | None = None,
        object_id: str | None = None,
        member_id: str | int | None = None,
        relation: str | None = None,
        from_created_date: str | None = None,
        until_created_date: str | None = None,
    ) -> int:
        """Return the number of matching data citations (one 1-row request)."""
        page = await self.search(
            subject_id=subject_id,
            object_id=object_id,
            member_id=member_id,
            relation=relation,
            from_created_date=from_created_date,
            until_created_date=until_created_date,
            page_size=1,
        )
        return page.total or 0


def _params(
    *,
    subject_id: str | None,
    object_id: str | None,
    member_id: str | int | None,
    relation: str | None,
    from_created_date: str | None,
    until_created_date: str | None,
    rows: int | None,
    page: int | None,
) -> dict[str, Any]:
    """Build and check the query parameters of one request."""
    if rows is not None:
        _check_page_size(rows)
    if isinstance(page, bool) or (page is not None and page < 0):
        raise ConfigurationError(f"page is 0-based and must be >= 0, got {page!r}.")
    candidates: dict[str, Any] = {
        "subject-id": normalize_doi(subject_id) if subject_id else None,
        "object-id": normalize_doi(object_id) if object_id else None,
        "member-id": str(member_id) if member_id is not None else None,
        "relation": relation,
        "from-created-date": from_created_date,
        "until-created-date": until_created_date,
        "rows": rows,
        "page": page,
    }
    return {key: value for key, value in candidates.items() if value is not None}


__all__ = ["DATACITATIONS_MAX_ROWS", "DATACITATIONS_PATH", "DataCitationsResource"]
