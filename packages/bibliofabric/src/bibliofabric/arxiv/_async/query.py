"""Resource for the arXiv query route (``/api/query``)."""

import re
from collections.abc import AsyncIterator, Sequence
from http import HTTPStatus
from typing import Any

import httpx

from bibliofabric import (
    OnError,
    Page,
    Resource,
    ValidationError,
    attached_request,
)
from bibliofabric._async.resources import _walk_pages
from bibliofabric.decode import decode_xml
from bibliofabric.exceptions import APIError, ConfigurationError, NotFoundError
from bibliofabric.ids import normalize_arxiv

from ..atom import parse_feed
from ..dialect import (
    ARXIV_BATCH_SIZE,
    ARXIV_DEFAULT_PAGE_SIZE,
    ARXIV_ITERATE_PAGE_SIZE,
    ARXIV_MAX_RESULTS_PER_PAGE,
    ARXIV_MAX_TOTAL_RESULTS,
    ARXIV_QUERY_DIALECT,
    parse_sort,
)
from ..models import ArxivEntry

#: A trailing version such as ``v2``.
_VERSION_SUFFIX = re.compile(r"v\d+$")

#: Supported ``on_error`` policies.
_VALID_ON_ERROR = frozenset({"raise", "skip"})


def _identity[E](record: E) -> E:
    """Pass a record through; the walk's per-record hook."""
    return record


def _check_on_error(on_error: OnError) -> None:
    """Raise unless ``on_error`` is a supported policy."""
    if on_error not in _VALID_ON_ERROR:
        raise ConfigurationError(
            f"on_error must be 'raise' or 'skip', got {on_error!r}."
        )


def _reject_unsupported(
    *, filters: object, select: object, cursor: object, page: object
) -> None:
    """Reject the base-search parameters the arXiv route does not take.

    ``filters`` competes with the arXiv query syntax, ``select`` has no
    wire parameter, and the route pages by ``offset`` rather than ``page``
    or ``cursor``.
    """
    if filters is not None:
        raise ConfigurationError(
            "QueryResource takes the arXiv query syntax as query=...; "
            "filters is not supported."
        )
    if select is not None:
        raise ConfigurationError(
            "The arXiv API has no field selection; select must stay None."
        )
    if cursor is not None:
        raise ConfigurationError(
            "The arXiv API pages by offset; pass offset= instead of cursor=."
        )
    if page is not None:
        raise ConfigurationError(
            "The arXiv API pages by offset; pass offset= instead of page=."
        )


def _parse_feed(response: httpx.Response) -> dict[str, Any]:
    """Parse ``response`` as an Atom feed and attach the response to errors."""
    try:
        return parse_feed(decode_xml(response))
    except ConfigurationError as error:
        raise ConfigurationError(
            error.message, request=attached_request(response), response=response
        ) from error
    except APIError as error:
        raise APIError(error.message, response=response) from error


class QueryResource(Resource[ArxivEntry]):
    """Search and look up papers through ``/api/query``.

    ``query`` is the arXiv search syntax (``ti:transformer AND cat:cs.CL``,
    ``au:bengio``, ``all:electron``); ``ids`` restricts the results to arXiv
    ids. Both may be combined, as the API allows. Every result is one paper
    version as an :class:`ArxivEntry`. The route pages by ``offset``, takes
    one ``sort`` value such as ``"submitted_date:desc"``, and answers Atom
    XML, including for errors: a malformed query comes back as HTTP 400 with
    an Atom error feed, which the client parses and raises as an APIError.
    """

    path = "query"
    model = ArxivEntry
    dialect = ARXIV_QUERY_DIALECT
    batch_size = ARXIV_BATCH_SIZE

    def _normalize_id(self, value: str) -> str:
        """Canonicalize one arXiv id; unparseable values come back empty."""
        return normalize_arxiv(str(value))

    def _record_keys(self, entity: ArxivEntry, field: str) -> list[str]:
        """Key one entry by its versioned id and its bare id.

        A requested bare id maps to the newest version the feed returned;
        a requested versioned id maps only when the feed returned exactly
        that version.
        """
        if field != "id":
            raise ConfigurationError(
                f"QueryResource keys arXiv papers by 'id' only, got {field!r}."
            )
        return [key for key in (entity.versioned_id, entity.arxiv_id) if key]

    async def search(
        self,
        filters: Any = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Any = None,
        ids: Sequence[str] | None = None,
        offset: int | None = None,
    ) -> Page[ArxivEntry]:
        """Return one page of results.

        ``offset`` is the 0-based start (the wire ``start`` parameter) and
        ``page_size`` the ``max_results`` value (at most 2000);
        ``offset + page_size`` may not pass 30,000, the documented reach of
        one query. ``sort`` reads ``"relevance"``, ``"submitted_date"`` or
        ``"updated"`` with ``:asc`` or ``:desc`` attached
        (``sort="submitted_date:desc"``); a bare field omits the wire
        ``sortOrder``, which the API treats as descending except for
        ``relevance``. ``ids`` takes at most 100 ids per call; use
        :meth:`batch_get` or :meth:`iterate` for more. ``page.total`` is
        ``opensearch:totalResults``; ``page.meta`` holds the feed ``id``,
        ``updated``, ``start``, and ``per_page``. ``params`` merges extra
        wire parameters into the request.
        """
        _reject_unsupported(filters=filters, select=select, cursor=cursor, page=page)
        _check_on_error(on_error)
        size = ARXIV_DEFAULT_PAGE_SIZE if page_size is None else page_size
        _check_page_size(size)
        start = 0 if offset is None else offset
        if (
            ids is not None
            and len([ids] if isinstance(ids, str) else list(ids)) > ARXIV_BATCH_SIZE
        ):
            raise ConfigurationError(
                f"search() takes at most {ARXIV_BATCH_SIZE} ids per call, got "
                f"{len(ids)}; use batch_get() or iterate() to look up more ids."
            )
        body, response = await self._fetch(
            _params(
                query=query,
                ids=ids,
                sort=sort,
                start=start,
                page_size=size,
                extra=params,
            )
        )
        with self._unwrap_context(response):
            entries = self._validate_records(
                self._unwrapper.results(body),
                on_error=on_error,
                failures=failures,
                request=attached_request(response),
                response=response,
            )
            total = self._unwrapper.total(body)
            meta = self._unwrapper.meta(body)
        return Page(
            results=entries,
            total=total,
            next_cursor=None,
            page=start // size + 1,
            meta=meta,
        )

    def iterate(
        self,
        filters: Any = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Any = None,
        params: Any = None,
        ids: Sequence[str] | None = None,
    ) -> AsyncIterator[ArxivEntry]:
        """Yield every result, page by page, up to ``limit`` or 30,000.

        Each page is one request, paced by the client settings (one request
        every three seconds by default). ``limit=0`` yields nothing without
        a request; a negative ``limit`` raises ``ConfigurationError``.
        ``ids`` go out in chunks of 100 ids, each chunk paged from ``start``
        0, and ``limit`` counts across all chunks. ``sort`` takes one value
        as in :meth:`search`.
        """
        _reject_unsupported(filters=filters, select=select, cursor=cursor, page=None)
        _check_on_error(on_error)
        if limit is not None and limit < 0:
            raise ConfigurationError(f"limit must not be negative, got {limit}.")
        size = ARXIV_ITERATE_PAGE_SIZE if page_size is None else page_size
        _check_page_size(size)
        wanted = (
            ARXIV_MAX_TOTAL_RESULTS
            if limit is None
            else min(limit, ARXIV_MAX_TOTAL_RESULTS)
        )
        id_chunks: list[Sequence[str] | None] = (
            [
                ids[begin : begin + ARXIV_BATCH_SIZE]
                for begin in range(0, len(ids), ARXIV_BATCH_SIZE)
            ]
            if ids is not None
            else [None]
        )
        return self._walk_chunks(
            id_chunks,
            query=query,
            sort=sort,
            size=size,
            wanted=wanted,
            on_error=on_error,
            failures=failures,
            on_page=on_page,
            params=params,
        )

    async def _walk_chunks(
        self,
        chunks: list[Sequence[str] | None],
        *,
        query: str | None,
        sort: str | Sequence[str] | None,
        size: int,
        wanted: int,
        on_error: OnError,
        failures: list[ValidationError] | None,
        on_page: Any,
        params: Any,
    ) -> AsyncIterator[ArxivEntry]:
        """Walk each id chunk from ``start`` 0; ``limit`` counts across chunks."""
        remaining = wanted
        for chunk in chunks:
            if remaining <= 0:
                return
            left = [remaining]

            def make_fetch(chunk: Sequence[str] | None, budget: list[int] = left):
                async def fetch_page(
                    state: str | None,
                ) -> tuple[list[ArxivEntry], str | None]:
                    start = int(state or 0)
                    page_size = min(size, budget[0], ARXIV_MAX_TOTAL_RESULTS - start)
                    body, response = await self._fetch(
                        _params(
                            query=query,
                            ids=chunk,
                            sort=sort,
                            start=start,
                            page_size=page_size,
                            extra=params,
                        )
                    )
                    with self._unwrap_context(response):
                        records = self._unwrapper.results(body)
                        entities = self._validate_records(
                            records,
                            on_error=on_error,
                            failures=failures,
                            request=attached_request(response),
                            response=response,
                        )
                        total = self._unwrapper.total(body)
                    fetched = len(records)
                    budget[0] -= fetched
                    following = None
                    next_start = start + fetched
                    if (
                        fetched
                        and fetched >= page_size
                        and next_start < ARXIV_MAX_TOTAL_RESULTS
                        and (total is None or next_start < total)
                    ):
                        following = str(next_start)
                    return entities, following

                return fetch_page

            yielded = 0
            async for entry in _walk_pages(
                make_fetch(chunk),
                _identity,
                start="0",
                limit=remaining,
                on_page=on_page,
            ):
                yield entry
                yielded += 1
            remaining -= yielded

    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Any = None,
    ) -> ArxivEntry:
        """Return one paper by arXiv id, with or without a version.

        Accepts ``1706.03762``, ``1706.03762v1``, ``hep-th/9711200``, and
        ``arXiv:`` or ``https://arxiv.org/abs/`` forms. Without a version the
        API answers the newest version. An unknown id raises
        :class:`NotFoundError`.
        """
        if select is not None:
            raise ConfigurationError(
                "The arXiv API has no field selection; select must stay None."
            )
        page = await self.search(None, ids=[str(id)], page_size=1, params=params)
        if not page.results:
            raise NotFoundError(f"No arXiv paper with id {id!r}.")
        return page.results[0]

    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when the id resolves to a paper; else ``False``.

        The arXiv API has no HEAD route; the probe costs one id lookup.
        """
        try:
            await self.get(id)
        except NotFoundError:
            return False
        return True

    async def count(
        self,
        filters: Any = None,
        *,
        query: str | None = None,
        params: Any = None,
        ids: Sequence[str] | None = None,
    ) -> int:
        """Return ``opensearch:totalResults`` for a query (one 1-result request)."""
        if filters is not None:
            raise ConfigurationError(
                "QueryResource takes the arXiv query syntax as query=...; "
                "filters is not supported."
            )
        page = await self.search(None, query=query, ids=ids, page_size=1, params=params)
        return page.total or 0

    async def _fetch_batch_chunk(
        self,
        field: str,
        chunk: list[str],
        *,
        select: Sequence[str] | None = None,
        params: Any = None,
    ) -> tuple[list[dict[str, Any]], httpx.Response]:
        """Fetch raw records for one ``batch_get`` chunk via ``id_list``."""
        if field != "id":
            raise ConfigurationError(
                f"QueryResource keys arXiv papers by 'id' only, got {field!r}."
            )
        if select is not None:
            raise ConfigurationError(
                "The arXiv API has no field selection; select must stay None."
            )
        body, response = await self._fetch(
            _params(ids=chunk, sort=None, start=0, page_size=len(chunk), extra=params)
        )
        with self._unwrap_context(response):
            records = self._unwrapper.results(body)
        return records, response

    async def _fetch(
        self, params: dict[str, Any]
    ) -> tuple[dict[str, Any], httpx.Response]:
        """Send one query request and parse the Atom feed.

        arXiv answers a malformed query with HTTP 400 and an Atom error
        feed, so the feed inside a 400 body is parsed instead of stopping
        at the status; every other error status re-raises.
        """
        try:
            response = await self._client.request("GET", self.path, params=params)
        except APIError as error:
            if (
                error.response is None
                or error.response.status_code != HTTPStatus.BAD_REQUEST
            ):
                raise
            response = error.response
        return _parse_feed(response), response


def _check_page_size(page_size: int) -> None:
    """Raise unless ``page_size`` fits one documented request."""
    if not 1 <= page_size <= ARXIV_MAX_RESULTS_PER_PAGE:
        raise ConfigurationError(
            f"page_size must be between 1 and {ARXIV_MAX_RESULTS_PER_PAGE}, "
            f"got {page_size}."
        )


def _params(
    *,
    query: str | None = None,
    ids: Sequence[str] | None,
    sort: str | Sequence[str] | None,
    start: int,
    page_size: int,
    extra: Any = None,
) -> dict[str, Any]:
    """Build and check the wire parameters of one request."""
    if not query and not ids:
        raise ConfigurationError("Pass a search query, ids, or both.")
    if start < 0 or start + page_size > ARXIV_MAX_TOTAL_RESULTS:
        raise ConfigurationError(
            f"start + page_size must stay within {ARXIV_MAX_TOTAL_RESULTS} "
            f"(start={start}, page_size={page_size})."
        )
    params: dict[str, Any] = {"start": start, "max_results": page_size}
    if query:
        params["search_query"] = query
    if ids is not None:
        id_values = [ids] if isinstance(ids, str) else list(ids)
        if not id_values:
            raise ConfigurationError("Pass a search query, ids, or both.")
        normalized = [normal for id in id_values if (normal := normalize_arxiv(id))]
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
    if sort is not None:
        params.update(parse_sort(sort))
    if extra:
        params.update(extra)
    return params


__all__ = ["QueryResource"]
