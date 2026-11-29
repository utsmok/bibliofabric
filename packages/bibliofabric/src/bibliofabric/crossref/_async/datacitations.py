"""Data citations resource: the beta ``/beta/datacitations`` route.

The public :class:`DataCitationsResource` composes a private core
:class:`~bibliofabric.Resource` view: paging, validation, ``on_error``
handling, and the ``next-page`` walk come from the core machinery, while the
citation-specific filter keywords keep their typed signatures (the generic
``filters``/``query``/``sort`` grammar does not fit this route).
"""

from collections.abc import AsyncIterator, Callable, Mapping, Sequence
from typing import Any

import httpx
from pydantic import BaseModel

from bibliofabric import OnError, unsupported_operation
from bibliofabric.exceptions import APIError, ConfigurationError, ValidationError
from bibliofabric.ids import normalize_doi
from bibliofabric.paging import Page, QueryDialect

from ..models import DataCitation
from ..unwrapper import DataCitationsUnwrapper
from .dialect import CrossrefResource

#: Path of the route, relative to the API origin (not to ``/v1``).
DATACITATIONS_PATH = "/beta/datacitations"

#: Largest ``rows`` value the route accepts; above it the route answers 400.
DATACITATIONS_MAX_ROWS = 1000

#: Query dialect of the beta route: 0-based page numbers double as the
#: resume cursor (``search()`` reports the next page number as
#: ``page.next_cursor``), so ``cursor_param`` and ``page_param`` name the
#: same wire parameter.
DataCitationsDialect = QueryDialect(
    page_size_param="rows",
    max_page_size=DATACITATIONS_MAX_ROWS,
    default_page_size=25,
    iterate_page_size=DATACITATIONS_MAX_ROWS,
    count_page_size=1,
    page_param="page",
    page_start=0,
    cursor_param="page",
    cursor_start="0",
)


def _envelope_int(message: dict[str, Any], key: str) -> int | None:
    """Read an integer field of ``message``.

    The beta route has sent booleans and non-numeric strings in its envelope;
    anything that is not an ``int`` or a digit string raises
    :class:`bibliofabric.APIError` with the envelope attached instead of
    The core's unwrap context attaches the request and
    response of the call that produced the payload.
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
        )
    return int(value)


def _bad_cursor(cursor: int | str) -> ConfigurationError:
    return ConfigurationError(f"cursor must be a 0-based page number, got {cursor!r}.")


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
        raise _bad_cursor(cursor)
    if isinstance(cursor, int):
        page = cursor
    elif isinstance(cursor, str) and cursor.isdecimal():
        page = int(cursor)
    else:
        raise _bad_cursor(cursor)
    if page < 0:
        raise _bad_cursor(cursor)
    return page


def _citation_filters(
    *,
    subject_id: str | None,
    object_id: str | None,
    member_id: str | int | None,
    relation: str | None,
    from_created_date: str | None,
    until_created_date: str | None,
) -> dict[str, Any]:
    """Build the query parameters carrying the citation filters."""
    candidates: dict[str, Any] = {
        "subject-id": normalize_doi(subject_id) if subject_id else None,
        "object-id": normalize_doi(object_id) if object_id else None,
        "member-id": str(member_id) if member_id is not None else None,
        "relation": relation,
        "from-created-date": from_created_date,
        "until-created-date": until_created_date,
    }
    return {key: value for key, value in candidates.items() if value is not None}


class _DataCitationsView(CrossrefResource[DataCitation]):
    """Core ``Resource`` machinery bound to the beta route.

    Paging, validation, and the ``next-page`` walk are inherited; only the
    envelope differs (``message.items`` results, 0-based ``next-page``).
    """

    path = DATACITATIONS_PATH
    model = DataCitation
    dialect = DataCitationsDialect

    def __init__(self, client: Any) -> None:
        super().__init__(client)
        # Resolve the route against the base URL's parent directory so it
        # stays beside the version segment (/v1) and a custom base_url path
        # prefix (https://mirror.example.org/crossref/v1) survives.
        self._url = str(httpx.URL(client.base_url).join(DATACITATIONS_PATH.lstrip("/")))

    def _search_path(self, query: str | None) -> str:
        """The route lives beside /v1, not under it, so return the joined URL."""
        return self._url

    def _search_params(
        self,
        *,
        filters: BaseModel | Mapping[str, Any] | None,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        params: Mapping[str, Any] | None,
    ) -> dict[str, Any]:
        """Build the query, omitting ``page`` on the unaddressed first page."""
        query_params = super()._search_params(
            filters=filters,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            params=params,
        )
        if page is None and cursor is None:
            query_params.pop(self.dialect.page_param, None)
        return query_params

    def _item_path(self, id: str | int) -> str:
        """No single-record route; get/exists are stubbed on the public class."""
        return self._url

    @property
    def _unwrapper(self) -> DataCitationsUnwrapper:
        """The beta route speaks the ``message`` envelope with 0-based pages."""
        return DataCitationsUnwrapper()


class DataCitationsResource:
    """Typed client for the Crossref Data Citations API (beta).

    Every filter is optional and the filters combine with AND:
    ``subject_id`` (DOI of the citing work), ``object_id`` (DOI of the cited
    dataset or software), ``member_id`` (Crossref member of the citing
    work), ``relation`` (for example ``references``), and
    ``from_created_date`` / ``until_created_date`` (when Crossref added the
    relationship; ``2025``, ``2025-01``, ``2025-01-01``, or
    ``2025-01-01T12:00``).

    The route has no single-record endpoint: ``get``, ``exists``, and
    ``batch_get`` are disabled. ``iterate`` follows the ``next-page`` page
    numbers, which ``search()`` reports as ``page.next_cursor``; a failed
    record raises by default, or is skipped into ``failures`` with
    ``on_error="skip"``.
    """

    get = unsupported_operation("get", use="search() or iterate()")
    exists = unsupported_operation("exists", use="search() or iterate()")
    batch_get = unsupported_operation("batch_get", use="search() or iterate()")

    def __init__(self, client: Any) -> None:
        self._view = _DataCitationsView(client)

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
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
    ) -> Page[DataCitation]:
        """Return one page of data citations.

        ``page`` is 0-based. ``page.next_cursor`` holds the next page number
        as a string, or ``None`` after the last page; ``page.total`` is the
        number of matching relationships.
        """
        if page_size is not None:
            _check_page_size(page_size)
        if isinstance(page, bool) or (page is not None and page < 0):
            raise ConfigurationError(f"page is 0-based and must be >= 0, got {page!r}.")
        return await self._view.search(
            None,
            page=page,
            page_size=page_size,
            on_error=on_error,
            failures=failures,
            params=_citation_filters(
                subject_id=subject_id,
                object_id=object_id,
                member_id=member_id,
                relation=relation,
                from_created_date=from_created_date,
                until_created_date=until_created_date,
            ),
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
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
    ) -> AsyncIterator[DataCitation]:
        """Yield every matching data citation, following ``next-page``.

        Arguments are checked before the first request: ``page_size`` must
        sit within the route's 1..1000 ``rows`` cap, ``limit`` must be
        non-negative, ``on_error`` must be ``"raise"`` or ``"skip"``, and
        ``cursor`` must be a 0-based page number (``page.next_cursor`` holds
        it as a string). ``on_page(page_number, next_page)`` runs after every
        fetched page and may be async. Iteration stops on an empty page, when
        ``next-page`` is absent, and when ``next-page`` repeats the current
        page, which guards against a beta-route paging loop.
        """
        _check_page_size(page_size)
        if limit is not None and limit < 0:
            raise ConfigurationError(f"limit must be non-negative, got {limit}.")
        resume = str(_start_page(cursor)) if cursor is not None else None
        return self._view.iterate(
            None,
            page_size=page_size,
            limit=limit,
            cursor=resume,
            on_error=on_error,
            failures=failures,
            on_page=on_page,
            params=_citation_filters(
                subject_id=subject_id,
                object_id=object_id,
                member_id=member_id,
                relation=relation,
                from_created_date=from_created_date,
                until_created_date=until_created_date,
            ),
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
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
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
        failures: list[ValidationError] | None = None,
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
        """Return the number of matching data citations (one 1-row request).

        Raises ``ConfigurationError`` when the route reports no total.
        """
        return await self._view.count(
            None,
            params=_citation_filters(
                subject_id=subject_id,
                object_id=object_id,
                member_id=member_id,
                relation=relation,
                from_created_date=from_created_date,
                until_created_date=until_created_date,
            ),
        )


__all__ = ["DATACITATIONS_MAX_ROWS", "DATACITATIONS_PATH", "DataCitationsResource"]
