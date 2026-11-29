"""The shared Crossref resource-client base; the sync twin is generated."""

from collections.abc import AsyncIterator, Callable, Mapping, Sequence
from typing import Any, ClassVar
from urllib.parse import quote

from pydantic import BaseModel

from bibliofabric import OnError, Resource
from bibliofabric.exceptions import ConfigurationError, ValidationError
from bibliofabric.paging import Page, QueryDialect

from ..dialect import (
    CURSOR_INCOMPATIBLE_SORTS,
    ITERATE_PAGE_SIZE,
    MAX_OFFSET_WINDOW,
    CrossrefOffsetDialect,
    _serialize_filters,
    _split_sort,
)


def _check_cursor_sort(sort: str | Sequence[str]) -> None:
    """Reject publication-date sorts that Crossref forbids with cursors."""
    field, _ = _split_sort(sort)
    if field in CURSOR_INCOMPATIBLE_SORTS:
        raise ConfigurationError(
            f"Cursor iteration cannot be combined with sort={field!r}: "
            "the Crossref API rejects cursor requests sorted by "
            f"{sorted(CURSOR_INCOMPATIBLE_SORTS)}. Iterate unsorted, or "
            "sort by a cursor-compatible field such as "
            "'is-referenced-by-count'."
        )


class CrossrefResource[E: BaseModel](Resource[E]):
    """Base for all Crossref resource clients.

    Subclasses declare ``path``, ``model``, and ``supports_filter`` (when the
    route accepts ``filter=``); the works family enables filters and overrides
    ``dialect`` with cursor-capable :data:`~bibliofabric.crossref.dialect.CrossrefDialect`,
    while the other routes use offset-only
    :data:`~bibliofabric.crossref.dialect.CrossrefOffsetDialect` or unpaged
    :data:`~bibliofabric.crossref.dialect.CrossrefUnpagedDialect` so unsupported list
    parameters fail fast client-side via :meth:`Resource._search_params`.
    """

    dialect: ClassVar[QueryDialect] = CrossrefOffsetDialect
    supports_filter: ClassVar[bool] = False
    # Crossref has no ``id`` filter outside the works routes, so the generic
    # ``batch_get`` request (``filter=id:...``) is answered with 400 on every
    # other route; the works family sets its own value.
    batch_size: ClassVar[int] = 0

    # --- hooks ---------------------------------------------------------

    def _build_filter_params(
        self, filters: BaseModel | Mapping[str, Any] | None
    ) -> dict[str, str]:
        """Serialize filter criteria into the single ``filter`` parameter."""
        if filters is None:
            return {}
        if isinstance(filters, BaseModel):
            dumped = filters.model_dump(exclude_none=True, by_alias=True)
        else:
            dumped = dict(filters)
        serialized = _serialize_filters(dumped)
        return {"filter": serialized} if serialized else {}

    def _format_sort(self, sort: str | Sequence[str]) -> dict[str, str]:
        """Split ``"field:desc"`` into ``sort=<field>`` plus ``order=<desc>``."""
        if self.dialect.sort_param is None:
            return {}
        field, order = _split_sort(sort)
        params: dict[str, str] = {self.dialect.sort_param: field}
        if order is not None:
            params["order"] = order
        return params

    def _build_batch_params(self, field: str, values: Sequence[str]) -> dict[str, Any]:
        """Encode one batch chunk as ORed repeated filter keys."""
        return {"filter": _serialize_filters({field: list(values)})}

    def _normalize_id(self, value: str | int) -> str:
        """Canonicalize an identifier; member and type ids may be ints."""
        return str(value).strip()

    def _item_path(self, id: str | int) -> str:
        """Return the single-entity path with the identifier percent-encoded."""
        normalized = self._normalize_id(id)
        if not normalized:
            raise ConfigurationError(
                f"{type(self).__name__}._item_path requires a non-empty id."
            )
        return f"{self.path.rstrip('/')}/{quote(normalized, safe='')}"

    # --- operations ----------------------------------------------------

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
        """Iterate all matching entities.

        Uses Crossref cursor paging on works routes and offset paging on
        non-works routes, defaulting to 1000 rows per page. Rejects the
        publication-date sorts the API no longer allows together with cursors
        (they fail mid-harvest with a 400); sort with a citation field or
        iterate unsorted.
        """
        if sort is not None and self.dialect.cursor_param is not None:
            _check_cursor_sort(sort)
        return super().iterate(
            filters,
            query=query,
            sort=sort,
            select=select,
            page_size=(
                ITERATE_PAGE_SIZE
                if page_size is None and self.dialect.page_size_param is not None
                else page_size
            ),
            limit=limit,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            on_page=on_page,
            params=params,
        )

    # --- internals -----------------------------------------------------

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
        self._check_route_params(filters=filters)
        if (
            cursor is not None
            and self.dialect.cursor_param is not None
            and sort is not None
        ):
            _check_cursor_sort(sort)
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
        if (
            cursor is None
            and page is not None
            and self.dialect.offset_param is not None
        ):
            if page < self.dialect.page_start:
                raise ConfigurationError(
                    f"page must be >= {self.dialect.page_start}, got {page}."
                )
            size = min(
                page_size if page_size is not None else self.dialect.default_page_size,
                self.dialect.max_page_size,
            )
            offset = (page - self.dialect.page_start) * size
            if offset + size > MAX_OFFSET_WINDOW:
                raise ConfigurationError(
                    f"The Crossref API caps offset paging at offset + rows <= "
                    f"{MAX_OFFSET_WINDOW} (requested offset {offset} + rows "
                    f"{size}); use iterate() for deep result sets."
                )
        return query_params

    def _check_route_params(
        self,
        *,
        filters: BaseModel | Mapping[str, Any] | None,
    ) -> None:
        """Reject ``filter`` on routes that do not accept it (they would 400)."""
        if filters is not None and not self.supports_filter:
            raise ConfigurationError(
                f"The Crossref /{self.path} route does not support filter."
            )

    async def _request_page(
        self, query_params: dict[str, Any], page: int | None
    ) -> Page[E]:
        """Fetch one list page and wrap it in a :class:`~bibliofabric.paging.Page`."""
        response = await self._client.request("GET", self.path, params=query_params)
        body = self._client._parse_body(response)
        unwrapper = self._client._unwrapper
        results = [
            self._validate(record, request=response.request, response=response)
            for record in unwrapper.results(body)
        ]
        return Page(
            results=results,
            total=unwrapper.total(body),
            next_cursor=unwrapper.next_cursor(body),
            page=page,
            meta=unwrapper.meta(body),
        )

    @staticmethod
    def _facet_param(facets: Sequence[str], count: int | None) -> str:
        """Serialize facet requests as ``name:*`` or ``name:<count>`` entries."""
        limit = str(count) if count is not None else "*"
        return ",".join(f"{name}:{limit}" for name in facets)
