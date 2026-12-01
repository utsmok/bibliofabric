"""Client for the origin routes of the archive API."""

from collections.abc import AsyncIterator, Callable, Mapping, Sequence
from typing import Any, override
from urllib.parse import quote

import httpx
from pydantic import BaseModel

from bibliofabric import OnError, Page
from bibliofabric._async.resources import _walk_pages
from bibliofabric.exceptions import ConfigurationError, ValidationError

from ..dialect import METADATA_SEARCH_MAX_LIMIT, ORIGINS_MAX_COUNT, SEARCH_MAX_LIMIT
from ..models import OriginSummary, OriginVisit
from .resources import SoftwareHeritageResource

_ORIGIN_SAFE = ":/@&=%+~,;!"
"""Characters kept raw when an origin URL travels inside a route path.

The archive API canonicalizes the origin URL in the path, so ``://`` and path
slashes must survive unquoted.
"""


def _origin_url(origin_url: str) -> str:
    """Return the origin URL for embedding in a route path."""
    stripped = origin_url.strip()
    if not stripped:
        raise ConfigurationError("origin_url must be a non-empty URL.")
    return quote(stripped, safe=_ORIGIN_SAFE)


def _pattern_url(pattern: str) -> str:
    """Return a search pattern for embedding in the search route path."""
    stripped = pattern.strip()
    if not stripped:
        raise ConfigurationError("The search pattern must be a non-empty string.")
    return quote(stripped, safe=_ORIGIN_SAFE)


def _total_from_header(response: httpx.Response) -> int | None:
    """Read the ``X-Total-Count`` header of an origin search page."""
    raw = response.headers.get("x-total-count")
    if raw is None:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def _identity(record: Any) -> Any:
    return record


class OriginsResource(SoftwareHeritageResource[OriginSummary]):
    """Client for the origin, origins, origin visit, and origin search routes.

    The search pages through the ``Link`` header: the ``next_cursor`` of a
    page is the absolute URL of the following page, and the total comes from
    the ``X-Total-Count`` header, which only the search route sends.
    """

    path = "origin"
    model = OriginSummary
    batch_size = 0

    @override
    def _item_path(self, id: str | int) -> str:
        """Return the ``GET /origin/{origin_url}/get/`` path for an origin."""
        return f"origin/{_origin_url(str(id))}/get/"

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> OriginSummary:
        """Fetch one origin by URL; an unknown origin raises ``NotFoundError``."""
        return await super().get(id, select=select, params=params)

    async def _origin_search_params(
        self,
        page_size: int | None,
        *,
        with_visit: bool | None,
        visit_type: str | None,
        use_ql: bool | None,
        params: Mapping[str, Any] | None,
    ) -> dict[str, Any]:
        """Build the query parameters of one origin search page."""
        self._check_limit(page_size, cap=SEARCH_MAX_LIMIT, name="page_size")
        query_params: dict[str, Any] = {}
        if page_size is not None:
            query_params["limit"] = page_size
        if with_visit is not None:
            query_params["with_visit"] = "true" if with_visit else "false"
        if visit_type is not None:
            query_params["visit_type"] = visit_type
        if use_ql is not None:
            query_params["use_ql"] = "true" if use_ql else "false"
        if params:
            query_params.update(params)
        return query_params

    def _check_search_options(
        self,
        sort: str | Sequence[str] | None,
        select: Sequence[str] | None,
        page: int | None,
    ) -> None:
        """Reject the options the search route has no parameters for."""
        if sort is not None:
            raise ConfigurationError("The origin search has no sort parameter.")
        if select is not None:
            raise ConfigurationError("The origin search has no field selection.")
        if page is not None:
            raise ConfigurationError(
                "The origin search pages through the Link header; pass the "
                "next_cursor of a page back as cursor= instead of page=."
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
        with_visit: bool | None = None,
        visit_type: str | None = None,
        use_ql: bool | None = None,
    ) -> Page[OriginSummary]:
        """Fetch one page of origins whose URL matches ``query``.

        ``query`` is required and case-insensitive upstream. ``page_size`` is
        the page size (upstream ``limit``, bounded to 1000). ``cursor`` is the
        ``next_cursor`` of an earlier page; the search then resumes from that
        page URL. The total comes from the ``X-Total-Count`` header.
        """
        self._check_list_error(on_error)
        self._check_search_options(sort, select, page)
        if filters is not None:
            raise ConfigurationError("The origin search takes no filters.")
        if cursor is not None:
            response = await self._client.request("GET", cursor)
        else:
            if not query:
                raise ConfigurationError(
                    "OriginsResource.search requires a URL pattern; pass it as query=."
                )
            query_params = await self._origin_search_params(
                page_size,
                with_visit=with_visit,
                visit_type=visit_type,
                use_ql=use_ql,
                params=params,
            )
            response = await self._client.request(
                "GET", f"origin/search/{_pattern_url(query)}/", params=query_params
            )
        body = self._client._parse_body(response)
        with self._unwrap_context(response):
            results = self._validated_page(
                response, body, on_error=on_error, failures=failures
            )
            next_cursor = self._next_cursor(response, body)
        return Page(
            results=results,
            total=_total_from_header(response),
            next_cursor=next_cursor,
        )

    def _validated_page(
        self,
        response: httpx.Response,
        records: Any,
        *,
        on_error: OnError,
        failures: list[ValidationError] | None,
    ) -> list[OriginSummary]:
        """Validate a list-route body; ``on_error="skip"`` drops bad records."""
        if not isinstance(records, list):
            raise ConfigurationError(
                f"Expected a list answer, got {type(records).__name__}."
            )
        validate = self._record_validator(OriginSummary, response, on_error, failures)
        return [
            entity for record in records if (entity := validate(record)) is not None
        ]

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
        with_visit: bool | None = None,
        visit_type: str | None = None,
        use_ql: bool | None = None,
    ) -> AsyncIterator[OriginSummary]:
        """Yield origin summaries page by page.

        With ``query`` the walk goes through the search route and honors
        ``with_visit``, ``visit_type``, ``use_ql``, and ``page_size`` (the
        upstream ``limit``). Without ``query`` it walks the plain ``/origins/``
        listing, where ``page_size`` is the upstream ``origin_count``. The
        walk stops at ``limit`` origins or when the ``Link`` header runs out.
        """
        if query is None and filters is None:
            self._check_limit(page_size, cap=ORIGINS_MAX_COUNT, name="page_size")
            path = "origins/"
            start_params = (
                {"origin_count": page_size} if page_size is not None else None
            )
        else:
            self._check_search_options(sort, select, None)
            if filters is not None:
                raise ConfigurationError("The origin search takes no filters.")
            if not query:
                raise ConfigurationError(
                    "OriginsResource.iterate requires a URL pattern; pass it as query=."
                )
            path = f"origin/search/{_pattern_url(query)}/"
            start_params = None

        async def fetch_page(cursor_state: str | None) -> tuple[list[Any], str | None]:
            if cursor_state is not None:
                response = await self._client.request("GET", cursor_state)
            elif start_params is not None or path == "origins/":
                response = await self._client.request("GET", path, params=start_params)
            else:
                query_params = await self._origin_search_params(
                    page_size,
                    with_visit=with_visit,
                    visit_type=visit_type,
                    use_ql=use_ql,
                    params=params,
                )
                response = await self._client.request("GET", path, params=query_params)
            body = self._client._parse_body(response)
            with self._unwrap_context(response):
                records = self._validated_page(
                    response, body, on_error=on_error, failures=failures
                )
                next_cursor = self._next_cursor(response, body)
            return records, next_cursor

        return _walk_pages(
            fetch_page, _identity, start=cursor, limit=limit, on_page=on_page
        )

    @override
    async def collect(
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
        with_visit: bool | None = None,
        visit_type: str | None = None,
        use_ql: bool | None = None,
    ) -> list[OriginSummary]:
        """Collect :meth:`iterate` output into a list, bounded by ``limit``."""
        return [
            origin
            async for origin in self.iterate(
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
                with_visit=with_visit,
                visit_type=visit_type,
                use_ql=use_ql,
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
        with_visit: bool | None = None,
        visit_type: str | None = None,
        use_ql: bool | None = None,
    ) -> OriginSummary | None:
        """Return the first origin whose URL matches ``query``, or ``None``."""
        page = await self.search(
            filters,
            query=query,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=params,
            with_visit=with_visit,
            visit_type=visit_type,
            use_ql=use_ql,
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
        """Return the total of a search from its ``X-Total-Count`` header.

        Only the search route reports a total; ``query`` is required.
        """
        if not query:
            raise ConfigurationError(
                "OriginsResource.count requires a URL pattern; pass it as query=."
            )
        if filters is not None:
            raise ConfigurationError("The origin search takes no filters.")
        response = await self._client.request(
            "GET", f"origin/search/{_pattern_url(query)}/", params=params
        )
        total = _total_from_header(response)
        if total is None:
            raise ConfigurationError(
                "The origin search answer carries no X-Total-Count header."
            )
        return total

    @override
    def _search_path(self, query: str | None) -> str:
        """The search route; the pattern travels in the path."""
        return f"origin/search/{_pattern_url(query or '')}/"

    async def search_metadata(
        self, fulltext: str, *, limit: int | None = None
    ) -> Page[OriginSummary]:
        """Search origins by their CodeMeta metadata full text.

        The route ranks matches, reports no total, and sends no ``Link``
        header, so one call returns everything the archive matches.
        """
        self._check_limit(limit, cap=METADATA_SEARCH_MAX_LIMIT)
        query_params: dict[str, Any] = {"fulltext": fulltext}
        if limit is not None:
            query_params["limit"] = limit
        response = await self._client.request(
            "GET", "origin/metadata-search/", params=query_params
        )
        body = self._client._parse_body(response)
        with self._unwrap_context(response):
            results = self._validated_page(
                response, body, on_error="raise", failures=None
            )
            next_cursor = self._next_cursor(response, body)
        return Page(results=results, next_cursor=next_cursor)

    async def visit(self, origin_url: str, visit_id: int) -> OriginVisit:
        """Fetch one visit of an origin through ``GET /origin/{url}/visit/{id}/``."""
        return await self._get_one(
            f"origin/{_origin_url(origin_url)}/visit/{visit_id}/", OriginVisit
        )

    async def visit_latest(
        self,
        origin_url: str,
        *,
        require_snapshot: bool | None = None,
        visit_type: str | None = None,
    ) -> OriginVisit:
        """Fetch the latest visit of an origin.

        ``require_snapshot=True`` asks for a visit that carries a snapshot;
        ``visit_type`` filters by visit type.
        """
        query_params: dict[str, Any] = {}
        if require_snapshot is not None:
            query_params["require_snapshot"] = "true" if require_snapshot else "false"
        if visit_type is not None:
            query_params["visit_type"] = visit_type
        return await self._get_one(
            f"origin/{_origin_url(origin_url)}/visit/latest/",
            OriginVisit,
            params=query_params or None,
        )

    async def visits(
        self,
        origin_url: str,
        *,
        page_size: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
    ) -> Page[OriginVisit]:
        """Fetch one page of the visits of an origin, newest first.

        ``page_size`` travels as the upstream ``per_page`` parameter; the
        ``next_cursor`` of the page is the URL of the following page.
        """
        self._check_list_error(on_error)
        self._check_limit(page_size, cap=ORIGINS_MAX_COUNT, name="page_size")
        params = {"per_page": page_size} if page_size is not None else None
        response = await self._client.request(
            "GET", f"origin/{_origin_url(origin_url)}/visits/", params=params
        )
        body = self._client._parse_body(response)
        with self._unwrap_context(response):
            if not isinstance(body, list):
                raise ConfigurationError(
                    f"Origin visits expected a list answer, got {type(body).__name__}."
                )
            validate = self._record_validator(OriginVisit, response, on_error, failures)
            results = [
                entity for record in body if (entity := validate(record)) is not None
            ]
            next_cursor = self._next_cursor(response, body)
        return Page(results=results, next_cursor=next_cursor)

    def iterate_visits(
        self,
        origin_url: str,
        *,
        page_size: int | None = None,
        limit: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
    ) -> AsyncIterator[OriginVisit]:
        """Yield the visits of an origin, newest first, page by page."""
        self._check_list_error(on_error)
        self._check_limit(page_size, cap=ORIGINS_MAX_COUNT, name="page_size")
        path = f"origin/{_origin_url(origin_url)}/visits/"
        params = {"per_page": page_size} if page_size is not None else None

        async def fetch_page(cursor_state: str | None) -> tuple[list[Any], str | None]:
            if cursor_state is None:
                response = await self._client.request("GET", path, params=params)
            else:
                response = await self._client.request("GET", cursor_state)
            body = self._client._parse_body(response)
            with self._unwrap_context(response):
                if not isinstance(body, list):
                    raise ConfigurationError(
                        f"Origin visits expected a list answer, got {type(body).__name__}."
                    )
                validate = self._record_validator(
                    OriginVisit, response, on_error, failures
                )
                records = [
                    entity
                    for record in body
                    if (entity := validate(record)) is not None
                ]
                next_cursor = self._next_cursor(response, body)
            return records, next_cursor

        return _walk_pages(fetch_page, _identity, limit=limit, on_page=on_page)


__all__ = ["OriginsResource"]
