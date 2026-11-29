"""Client for the arXiv query route (``/api/query``)."""

import re
from collections.abc import AsyncIterator, Sequence
from http import HTTPStatus
from typing import Any

import httpx

from bibliofabric import (
    BaseApiClient,
    OnError,
    Page,
    ValidationError,
    attached_request,
    validate_model,
)
from bibliofabric.exceptions import APIError, ConfigurationError, NotFoundError
from bibliofabric.ids import normalize_arxiv

from ..atom import parse_feed
from ..dialect import (
    DEFAULT_PAGE_SIZE,
    MAX_RESULTS_PER_PAGE,
    MAX_TOTAL_RESULTS,
    SORT_BY,
    SORT_ORDER,
)
from ..models import ArxivEntry

#: Ids per ``id_list`` request in :meth:`QueryClient.batch_get`; keeps the
#: URL short.
BATCH_SIZE = 100

#: A trailing version such as ``v2``.
_VERSION_SUFFIX = re.compile(r"v\d+$")

#: Supported ``on_error`` policies.
_VALID_ON_ERROR = frozenset({"raise", "skip"})


class QueryClient:
    """Search and look up papers through ``/api/query``.

    ``query`` is the arXiv search syntax (``ti:transformer AND cat:cs.CL``,
    ``au:bengio``, ``all:electron``); ``ids`` restricts the results to arXiv
    ids. Both may be combined, as the API allows. Every result is one paper
    version as an :class:`ArxivEntry`.
    """

    def __init__(self, client: BaseApiClient) -> None:
        self._client = client

    async def search(
        self,
        query: str | None = None,
        *,
        ids: Sequence[str] | None = None,
        sort_by: str | None = None,
        sort_order: str | None = None,
        start: int = 0,
        page_size: int = DEFAULT_PAGE_SIZE,
        on_error: OnError = "raise",
        failures: list[tuple[dict[str, Any], Exception]] | None = None,
    ) -> Page[ArxivEntry]:
        """Return one page of results.

        ``start`` is the 0-based offset and ``page_size`` the
        ``max_results`` value (at most 2000). ``start + page_size`` may not
        pass 30,000, the documented reach of one query. ``page.total`` is
        ``opensearch:totalResults``; ``page.meta`` holds the feed ``id``,
        ``updated``, ``start``, and ``per_page``. ``ids`` takes at most
        100 ids; blank values are dropped.
        """
        _check_on_error(on_error)
        _check_page_size(page_size)
        if ids is not None and len(ids) > BATCH_SIZE:
            raise ConfigurationError(
                f"search() takes at most {BATCH_SIZE} ids per call, got "
                f"{len(ids)}; use batch_get() or iterate() to look up more ids."
            )
        params = _params(
            query=query,
            ids=ids,
            sort_by=sort_by,
            sort_order=sort_order,
            start=start,
            page_size=page_size,
        )
        body, response = await self._fetch(params)
        entries = _validate(
            self._client.unwrapper.results(body),
            response=response,
            on_error=on_error,
            failures=failures,
        )
        unwrapper = self._client.unwrapper
        return Page(
            results=entries,
            total=unwrapper.total(body),
            next_cursor=None,
            page=start // page_size + 1,
            meta=unwrapper.meta(body),
        )

    async def iterate(
        self,
        query: str | None = None,
        *,
        ids: Sequence[str] | None = None,
        sort_by: str | None = None,
        sort_order: str | None = None,
        page_size: int = 100,
        limit: int | None = None,
        on_error: OnError = "raise",
        failures: list[tuple[dict[str, Any], Exception]] | None = None,
    ) -> AsyncIterator[ArxivEntry]:
        """Yield every result, page by page, up to ``limit`` or 30,000.

        Each page is one request, paced by the client settings (one request
        every three seconds by default). ``limit=0`` yields nothing without
        a request; a negative ``limit`` raises ``ConfigurationError``.
        ``ids`` go out in chunks of ``BATCH_SIZE`` ids, each chunk paged
        from ``start`` 0, and ``limit`` counts across all chunks.
        """
        _check_on_error(on_error)
        _check_page_size(page_size)
        if limit is not None and limit < 0:
            raise ConfigurationError(f"limit must not be negative, got {limit}.")
        if limit == 0:
            return
        wanted = MAX_TOTAL_RESULTS if limit is None else min(limit, MAX_TOTAL_RESULTS)
        chunks: list[Sequence[str] | None] = (
            [
                ids[begin : begin + BATCH_SIZE]
                for begin in range(0, len(ids), BATCH_SIZE)
            ]
            if ids is not None
            else [None]
        )
        for chunk in chunks:
            start = 0
            while wanted > 0 and start < MAX_TOTAL_RESULTS:
                size = min(page_size, wanted, MAX_TOTAL_RESULTS - start)
                body, response = await self._fetch(
                    _params(
                        query=query,
                        ids=chunk,
                        sort_by=sort_by,
                        sort_order=sort_order,
                        start=start,
                        page_size=size,
                    )
                )
                records = self._client.unwrapper.results(body)
                for record in records:
                    entry = _validate_one(
                        record, response=response, on_error=on_error, failures=failures
                    )
                    if entry is not None:
                        yield entry
                start += len(records)
                wanted -= len(records)
                total = self._client.unwrapper.total(body)
                if (
                    not records
                    or len(records) < size
                    or (total is not None and start >= total)
                ):
                    break

    async def get(self, id: str) -> ArxivEntry:
        """Return one paper by arXiv id, with or without a version.

        Accepts ``1706.03762``, ``1706.03762v1``, ``hep-th/9711200``, and
        ``arXiv:`` or ``https://arxiv.org/abs/`` forms. Without a version the
        API answers the newest version. An unknown id raises
        :class:`NotFoundError`.
        """
        wanted = normalize_arxiv(id)
        if not wanted:
            raise ConfigurationError("id must be a non-empty arXiv id.")
        page = await self.search(ids=[wanted], page_size=1)
        if not page.results:
            raise NotFoundError(f"No arXiv paper with id {id!r}.")
        return page.results[0]

    async def batch_get(
        self,
        ids: Sequence[str],
        *,
        on_error: OnError = "raise",
        failures: list[tuple[dict[str, Any], Exception]] | None = None,
    ) -> dict[str, ArxivEntry]:
        """Return the papers for many ids, keyed by the normalized input id.

        Sends ``id_list`` requests of up to 100 ids and drops blank ids.
        An id without a version maps to the newest version of the paper; an
        id with one maps to that version. Unknown ids are absent from the
        result. With ``on_error="skip"``, entries that fail validation are
        dropped and recorded in ``failures``.
        """
        _check_on_error(on_error)
        wanted = list(
            dict.fromkeys(normal for id in ids if (normal := normalize_arxiv(id)))
        )
        found: dict[str, ArxivEntry] = {}
        for begin in range(0, len(wanted), BATCH_SIZE):
            chunk = wanted[begin : begin + BATCH_SIZE]
            page = await self.search(
                ids=chunk, page_size=len(chunk), on_error=on_error, failures=failures
            )
            by_version = {entry.versioned_id: entry for entry in page.results}
            by_base: dict[str, ArxivEntry] = {}
            for entry in page.results:
                base = entry.arxiv_id
                if base is None:
                    continue
                kept = by_base.get(base)
                if kept is None or (entry.version or 0) > (kept.version or 0):
                    by_base[base] = entry
            for id in chunk:
                entry = by_version.get(id) or by_base.get(id)
                if entry is not None:
                    found[id] = entry
        return found

    async def count(
        self, query: str | None = None, *, ids: Sequence[str] | None = None
    ) -> int:
        """Return ``opensearch:totalResults`` for a query (one 1-result request)."""
        page = await self.search(query, ids=ids, page_size=1)
        return page.total or 0

    async def collect(
        self,
        query: str | None = None,
        *,
        ids: Sequence[str] | None = None,
        sort_by: str | None = None,
        sort_order: str | None = None,
        page_size: int = 100,
        limit: int | None = None,
        on_error: OnError = "raise",
        failures: list[tuple[dict[str, Any], Exception]] | None = None,
    ) -> list[ArxivEntry]:
        """Collect ``iterate()`` output into a list, optionally bounded."""
        return [
            entry
            async for entry in self.iterate(
                query,
                ids=ids,
                sort_by=sort_by,
                sort_order=sort_order,
                page_size=page_size,
                limit=limit,
                on_error=on_error,
                failures=failures,
            )
        ]

    async def first(
        self,
        query: str | None = None,
        *,
        ids: Sequence[str] | None = None,
        sort_by: str | None = None,
        sort_order: str | None = None,
        on_error: OnError = "raise",
        failures: list[tuple[dict[str, Any], Exception]] | None = None,
    ) -> ArxivEntry | None:
        """Return the first matching entry, or ``None`` when there is none."""
        results = await self.collect(
            query,
            ids=ids,
            sort_by=sort_by,
            sort_order=sort_order,
            page_size=1,
            limit=1,
            on_error=on_error,
            failures=failures,
        )
        return results[0] if results else None

    async def _fetch(
        self, params: dict[str, Any]
    ) -> tuple[dict[str, Any], httpx.Response]:
        """Send one query request and parse the Atom feed.

        arXiv answers a malformed query with HTTP 400 and an Atom error
        feed, so the feed inside a 400 body is parsed instead of stopping
        at the status; every other error status re-raises.
        """
        try:
            response = await self._client.request("GET", "query", params=params)
        except APIError as error:
            if (
                error.response is None
                or error.response.status_code != HTTPStatus.BAD_REQUEST
            ):
                raise
            response = error.response
        return _parse_feed(response), response


def _check_on_error(on_error: OnError) -> None:
    """Raise unless ``on_error`` is a supported policy."""
    if on_error not in _VALID_ON_ERROR:
        raise ConfigurationError(
            f"on_error must be 'raise' or 'skip', got {on_error!r}."
        )


def _check_page_size(page_size: int) -> None:
    """Raise unless ``page_size`` fits one documented request."""
    if not 1 <= page_size <= MAX_RESULTS_PER_PAGE:
        raise ConfigurationError(
            f"page_size must be between 1 and {MAX_RESULTS_PER_PAGE}, got {page_size}."
        )


def _parse_feed(response: httpx.Response) -> dict[str, Any]:
    """Parse ``response`` as an Atom feed and attach the response to errors."""
    try:
        return parse_feed(response.text)
    except ConfigurationError as error:
        raise ConfigurationError(
            error.message, request=attached_request(response), response=response
        ) from error
    except APIError as error:
        raise APIError(error.message, response=response) from error


def _params(
    *,
    query: str | None,
    ids: Sequence[str] | None,
    sort_by: str | None,
    sort_order: str | None,
    start: int,
    page_size: int,
) -> dict[str, Any]:
    """Build and check the query parameters of one request."""
    if not query and not ids:
        raise ConfigurationError("Pass a search query, ids, or both.")
    _check_page_size(page_size)
    if start < 0 or start + page_size > MAX_TOTAL_RESULTS:
        raise ConfigurationError(
            f"start + page_size must stay within {MAX_TOTAL_RESULTS} "
            f"(start={start}, page_size={page_size})."
        )
    if sort_by is not None and sort_by not in SORT_BY:
        raise ConfigurationError(f"sort_by must be one of {sorted(SORT_BY)}.")
    if sort_order is not None and sort_order not in SORT_ORDER:
        raise ConfigurationError(f"sort_order must be one of {sorted(SORT_ORDER)}.")
    params: dict[str, Any] = {"start": start, "max_results": page_size}
    if query:
        params["search_query"] = query
    if ids is not None:
        normalized = [normal for id in ids if (normal := normalize_arxiv(id))]
        if not normalized:
            raise ConfigurationError(
                "ids normalize to nothing; pass arXiv ids such as "
                "'1706.03762' or 'hep-th/9711200'."
            )
        versioned_old_style = [
            id for id in normalized if "/" in id and _VERSION_SUFFIX.search(id)
        ]
        if versioned_old_style:
            raise ConfigurationError(
                "arXiv answers HTTP 500 for old-style ids with a version in "
                f"id_list ({', '.join(versioned_old_style)}); pass the id "
                "without its version to get the newest one."
            )
        params["id_list"] = ",".join(normalized)
    if sort_by is not None:
        params["sortBy"] = sort_by
    if sort_order is not None:
        params["sortOrder"] = sort_order
    return params


def _validate(
    records: list[dict[str, Any]],
    *,
    response: httpx.Response,
    on_error: OnError,
    failures: list[tuple[dict[str, Any], Exception]] | None,
) -> list[ArxivEntry]:
    """Validate entry dicts; with ``on_error="skip"`` drop and record bad ones."""
    validated = (
        _validate_one(record, response=response, on_error=on_error, failures=failures)
        for record in records
    )
    return [entry for entry in validated if entry is not None]


def _validate_one(
    record: dict[str, Any],
    *,
    response: httpx.Response,
    on_error: OnError,
    failures: list[tuple[dict[str, Any], Exception]] | None,
) -> ArxivEntry | None:
    """Validate one entry dict; ``None`` when skipped under ``on_error="skip"``."""
    try:
        return validate_model(
            ArxivEntry, record, request=attached_request(response), response=response
        )
    except ValidationError as error:
        if on_error == "raise":
            raise
        if failures is not None:
            failures.append((record, error))
        return None


__all__ = ["BATCH_SIZE", "QueryClient"]
