"""Resources for the VIAF cluster routes and the SRU search route."""

from collections.abc import AsyncIterator, Callable, Mapping, Sequence
from typing import Any, override
from urllib.parse import quote
from xml.etree.ElementTree import Element

import httpx
from pydantic import BaseModel

from bibliofabric import (
    OnError,
    Page,
    Resource,
    ValidationError,
    attached_request,
    unsupported_operation,
    validate_model,
)
from bibliofabric._async.resources import _walk_pages
from bibliofabric.decode import decode_xml
from bibliofabric.exceptions import APIError, ConfigurationError, NotFoundError
from bibliofabric.ids import normalize_viaf

from ..cluster import parse_cluster
from ..dialect import (
    VIAF_BRIEF_DEFAULT_PAGE_SIZE,
    VIAF_BRIEF_MAX_PAGE_SIZE,
    VIAF_DEFAULT_PAGE_SIZE,
    VIAF_DIALECT,
    VIAF_MAX_PAGE_SIZE,
    VIAF_SORT_KEY,
)
from ..models import ViafBriefCluster, ViafCluster, ViafExplain
from ..sru import parse_explain, parse_search_response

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


def _reject(
    *, filters: object, select: object, cursor_used: bool, page_used: bool
) -> None:
    """Reject the parameter combinations the SRU route does not take."""
    if filters is not None:
        raise ConfigurationError(
            "The VIAF search takes the CQL query syntax as query=...; "
            "filters is not supported. Build queries with cql()."
        )
    if select is not None:
        raise ConfigurationError(
            "The VIAF API has no field selection; select must stay None."
        )


def _start_from(*, cursor: str | None, page: int | None, page_size: int) -> int:
    """Return the 1-based ``startRecord`` for one request."""
    if cursor is not None and page is not None:
        raise ConfigurationError(
            "Pass cursor= or page=, not both; both carry the SRU startRecord."
        )
    if cursor is not None:
        try:
            start = int(cursor)
        except ValueError as error:
            raise ConfigurationError(
                f"cursor must be the SRU startRecord as a string, got {cursor!r}."
            ) from error
    elif page is not None:
        if page < 1:
            raise ConfigurationError(f"page must be 1 or above, got {page}.")
        start = (page - 1) * page_size + 1
    else:
        start = 1
    if start < 1:
        raise ConfigurationError(
            f"The SRU startRecord is 1-based; start {start} is out of range."
        )
    return start


class ViafResource[E: BaseModel](Resource[E]):
    """Shared SRU search implementation of the two cluster record schemas.

    The full schema answers at most 10 clusters per page; the BriefVIAF
    schema answers at most 250. Subclasses set ``model``,
    ``record_schema`` (``None`` for full clusters, ``"BriefVIAF"`` for
    brief), ``max_page_size``, and ``default_page_size``.
    """

    search_path = "search"
    record_schema: str | None = None
    max_page_size: int = VIAF_MAX_PAGE_SIZE
    default_page_size: int = VIAF_DEFAULT_PAGE_SIZE
    batch_size = 0

    @override
    def _normalize_id(self, value: str) -> str:
        """Canonicalize one VIAF cluster id."""
        return normalize_viaf(value)

    def _params(
        self,
        query: str | None,
        *,
        start: int,
        page_size: int,
        sort: str | None,
        extra: Mapping[str, Any] | None,
        operation: str | None = None,
    ) -> dict[str, Any]:
        """Build and check the wire parameters of one request."""
        params: dict[str, Any] = {}
        if operation is not None:
            params["operation"] = operation
        elif query:
            params["query"] = query
        else:
            raise ConfigurationError("Pass a CQL query string as query=.")
        if page_size < 1 or page_size > self.max_page_size:
            raise ConfigurationError(
                f"page_size must be between 1 and {self.max_page_size} for this "
                f"record schema, got {page_size}. The server silently clamps "
                "larger values."
            )
        if start < 1:
            raise ConfigurationError(
                f"The SRU startRecord is 1-based; got start {start}."
            )
        params["maximumRecords"] = page_size
        params["startRecord"] = start
        if sort is not None and sort != VIAF_SORT_KEY:
            raise ConfigurationError(
                f"The VIAF search accepts only sort={VIAF_SORT_KEY!r}, got {sort!r}."
            )
        if sort is not None:
            params["sortKey"] = sort
        if self.record_schema is not None:
            params["recordSchema"] = self.record_schema
        if extra:
            params.update(extra)
        return params

    async def _fetch(
        self, params: dict[str, Any]
    ) -> tuple[dict[str, Any], httpx.Response]:
        """Send one search request and parse the SRU XML answer."""
        response = await self._client.request("GET", self.search_path, params=params)
        return self._parse_sru(response), response

    def _parse_sru(self, response: httpx.Response) -> dict[str, Any]:
        """Parse one SRU answer, attaching the response to parse errors."""
        try:
            root: Element = decode_xml(response)
            return parse_search_response(root)
        except APIError as error:
            if error.response is None:
                error.response = response
            raise

    def _page(
        self,
        body: dict[str, Any],
        response: httpx.Response,
        *,
        start: int,
        page_size: int,
        on_error: OnError,
        failures: list[ValidationError] | None,
    ) -> Page[E]:
        """Validate the records of one parsed SRU answer into a ``Page``."""
        with self._unwrap_context(response):
            records = [entry.get("cluster", {}) for entry in body["records"]]
            entities = self._validate_records(
                records,
                on_error=on_error,
                failures=failures,
                request=attached_request(response),
                response=response,
            )
            total = body.get("numberOfRecords")
            next_record = body.get("nextRecordPosition")
            following = None
            if next_record is not None and (total is None or next_record <= total):
                following = str(next_record)
            echoed = body.get("echoed") or {}
            meta = {
                "version": body.get("version"),
                "record_positions": [
                    entry.get("recordPosition") for entry in body["records"]
                ],
                "record_schemas": [
                    entry.get("recordSchema") for entry in body["records"]
                ],
                **echoed,
            }
        return Page(
            results=entities,
            total=total,
            next_cursor=following,
            page=(start - 1) // page_size + 1,
            meta=meta,
        )

    @override
    async def search(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[E]:
        """Return one page of clusters.

        ``query`` is the CQL query string (``local.personalNames all "tolkien"``);
        the helper :func:`bibliofabric.viaf.cql` builds one. ``page`` and
        ``page_size`` map to the 1-based SRU ``startRecord`` and
        ``maximumRecords``; ``cursor`` carries a ``startRecord`` directly,
        as :attr:`Page.next_cursor` does. The server caps a full-cluster
        page at 10 records and a BriefVIAF page at 250; larger values raise
        :class:`ConfigurationError` here instead of being clamped upstream.
        ``sort`` accepts only ``"holdingscount"``. ``page.meta`` carries the
        echoed request and the SRU record positions.
        """
        _reject(
            filters=filters,
            select=select,
            cursor_used=cursor is not None,
            page_used=page is not None,
        )
        _check_on_error(on_error)
        size = self.default_page_size if page_size is None else page_size
        start = _start_from(cursor=cursor, page=page, page_size=size)
        sort_key = sort if isinstance(sort, str) or sort is None else None
        if isinstance(sort, Sequence) and not isinstance(sort, str):
            if len(sort) > 1:
                raise ConfigurationError(
                    "The VIAF search accepts one sort value, got "
                    f"{len(sort)}: {sort!r}."
                )
            sort_key = sort[0] if sort else None
        body, response = await self._fetch(
            self._params(
                query, start=start, page_size=size, sort=sort_key, extra=params
            )
        )
        return self._page(
            body,
            response,
            start=start,
            page_size=size,
            on_error=on_error,
            failures=failures,
        )

    @override
    def iterate(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> AsyncIterator[E]:
        """Yield every matching cluster, page by page, up to ``limit``.

        Pages follow the SRU ``nextRecordPosition`` of each answer. Each
        page is one request, paced by the client settings. ``limit=0``
        yields nothing without a request.
        """
        _reject(
            filters=filters,
            select=select,
            cursor_used=cursor is not None,
            page_used=False,
        )
        _check_on_error(on_error)
        if limit is not None and limit < 0:
            raise ConfigurationError(f"limit must not be negative, got {limit}.")
        size = self.default_page_size if page_size is None else page_size
        start = _start_from(cursor=cursor, page=None, page_size=size)
        sort_key = sort if isinstance(sort, str) or sort is None else None
        return self._walk(
            query=query,
            sort_key=sort_key,
            size=size,
            start=start,
            wanted=limit,
            on_error=on_error,
            failures=failures,
            on_page=on_page,
            params=params,
        )

    async def _walk(
        self,
        *,
        query: str | None,
        sort_key: str | None,
        size: int,
        start: int,
        wanted: int | None,
        on_error: OnError,
        failures: list[ValidationError] | None,
        on_page: Callable[[int, str | None], Any] | None,
        params: Mapping[str, Any] | None,
    ) -> AsyncIterator[E]:
        """Walk the SRU pages of one query from ``start``."""
        budget = [wanted if wanted is not None else -1]

        async def fetch_page(state: str | None) -> tuple[list[E], str | None]:
            cursor_start = int(state) if state is not None else start
            page_size = size
            if budget[0] >= 0:
                page_size = min(page_size, budget[0])
            body, response = await self._fetch(
                self._params(
                    query,
                    start=cursor_start,
                    page_size=page_size,
                    sort=sort_key,
                    extra=params,
                )
            )
            page = self._page(
                body,
                response,
                start=cursor_start,
                page_size=page_size,
                on_error=on_error,
                failures=failures,
            )
            fetched = len(page.results)
            if budget[0] >= 0:
                budget[0] -= fetched
            return page.results, page.next_cursor

        async for entity in _walk_pages(  # noqa: UP028 (sync twin keeps a plain loop)
            fetch_page, _identity, start=str(start), limit=wanted, on_page=on_page
        ):
            yield entity

    @override
    async def collect(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        limit: int | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> list[E]:
        """Collect the output of :meth:`iterate` into a list, bounded by ``limit``."""
        return [
            entity
            async for entity in self.iterate(
                filters,
                query=query,
                sort=sort,
                select=select,
                page_size=page_size,
                limit=limit,
                cursor=cursor,
                on_error=on_error,
                failures=failures,
                on_page=on_page,
                params=params,
            )
        ]

    @override
    async def first(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page_size: int | None = 1,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> E | None:
        """Return the first matching cluster, or ``None`` when there is none."""
        page = await self.search(
            filters,
            query=query,
            sort=sort,
            select=select,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=params,
        )
        return page.results[0] if page.results else None

    @override
    async def count(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> int:
        """Return ``numberOfRecords`` of the query (one 1-record request)."""
        page = await self.search(filters, query=query, page_size=1, params=params)
        return page.total or 0


class ClustersResource(ViafResource[ViafCluster]):
    """Client for the cluster routes: lookups by id and full-cluster search.

    Every read of this resource answers the full VIAFCluster XML, which the
    client validates into :class:`bibliofabric.viaf.ViafCluster` models.
    """

    model = ViafCluster
    dialect = VIAF_DIALECT
    path = ""

    async def _get_cluster(self, path: str) -> ViafCluster:
        """Fetch one cluster XML document from ``path`` and validate it."""
        response = await self._client.request("GET", path)
        try:
            root: Element = decode_xml(response)
        except APIError as error:
            if error.response is None:
                error.response = response
            raise
        fragment = (
            root
            if root.tag.endswith("}VIAFCluster") or root.tag == "VIAFCluster"
            else None
        )
        if fragment is None:
            raise APIError(
                "VIAF answered a cluster lookup without a VIAFCluster element.",
                response=response,
            )
        return validate_model(
            ViafCluster,
            parse_cluster(fragment),
            request=attached_request(response),
            response=response,
        )

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> ViafCluster:
        """Return one cluster by VIAF id; an unknown id raises ``NotFoundError``.

        Accepts the bare number (``102333412``), a zero-padded number, and
        the ``https://viaf.org/viaf/102333412`` URL form. The API answers
        404 for a trailing slash after the id.
        """
        if select is not None:
            raise ConfigurationError(
                "The VIAF API has no field selection; select must stay None."
            )
        del params  # the cluster route takes no query parameters
        return await self._get_cluster(self._item_path(id))

    @override
    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when the id resolves to a cluster; else ``False``.

        The API answers ``HEAD`` as the HTML site redirect, so the probe
        costs one ``GET``.
        """
        try:
            await self.get(id)
        except NotFoundError:
            return False
        return True

    async def by_lccn(self, lccn: str) -> ViafCluster:
        """Return the cluster an LCCN resolves to, for example ``n79032879``."""
        cleaned = lccn.strip()
        if not cleaned:
            raise ConfigurationError("by_lccn needs a non-empty LCCN.")
        return await self._get_cluster(f"lccn/{quote(cleaned, safe='')}")

    async def by_source_id(self, source_code: str, local_id: str) -> ViafCluster:
        """Return the cluster one authority file's local id resolves to.

        ``source_code`` is an authority file code such as ``LC``, ``DNB``,
        ``BNF``, or ``WKP``; ``local_id`` is that file's own id, for
        example ``by_source_id("LC", "n 78015294")``. The pipe between the
        two stays unencoded on the wire.
        """
        code = source_code.strip()
        local = local_id.strip()
        if not code or not local:
            raise ConfigurationError(
                "by_source_id needs a non-empty source code and local id."
            )
        return await self._get_cluster(
            f"sourceID/{quote(code, safe='')}|{quote(local, safe='')}"
        )

    async def explain(self) -> ViafExplain:
        """Return the SRU ``explain`` facts of the search service."""
        response = await self._client.request(
            "GET", self.search_path, params={"operation": "explain"}
        )
        try:
            root: Element = decode_xml(response)
        except APIError as error:
            if error.response is None:
                error.response = response
            raise
        return validate_model(
            ViafExplain,
            parse_explain(root),
            request=attached_request(response),
            response=response,
        )


class BriefClustersResource(ViafResource[ViafBriefCluster]):
    """Client for the BriefVIAF search schema.

    The brief schema carries only the cluster id, the name type, the
    headings, and the titles, at up to 250 records per page. Lookups by id
    live on :attr:`ViafClient.clusters`.
    """

    model = ViafBriefCluster
    dialect = VIAF_DIALECT
    record_schema = "BriefVIAF"
    max_page_size = VIAF_BRIEF_MAX_PAGE_SIZE
    default_page_size = VIAF_BRIEF_DEFAULT_PAGE_SIZE

    get = unsupported_operation("get", use="client.clusters.get(id)")
    exists = unsupported_operation("exists", use="client.clusters.exists(id)")


__all__ = ["BriefClustersResource", "ClustersResource"]
