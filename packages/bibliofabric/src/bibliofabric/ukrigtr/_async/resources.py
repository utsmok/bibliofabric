"""Shared constants, the query dialect, and the resource base of the GTR client."""

from collections.abc import Mapping, Sequence
from typing import Any

from pydantic import BaseModel

from bibliofabric import BaseApiClient, OnError, Resource, ValidationError
from bibliofabric.exceptions import ConfigurationError
from bibliofabric.paging import Page, QueryDialect

#: Base URL of the Gateway to Research (GTR-2) API.
UKRIGTR_API_BASE_URL = "https://gtr.ukri.org/gtr/api/"

#: The GTR-2 API pages with ``p`` (1-based page number) and ``s`` (page size,
#: between 10 and 100; the upstream default is 20). A page number beyond the
#: last page answers 404. Free text search uses ``q``; sorting uses ``sf``
#: (field code) and ``so`` (``A`` or ``D``). ``count()`` requests a page of
#: 10 because the API rejects smaller sizes.
UKRIGTR_DIALECT = QueryDialect(
    page_size_param="s",
    max_page_size=100,
    default_page_size=20,
    iterate_page_size=100,
    page_param="p",
    page_start=1,
    offset_param=None,
    cursor_param=None,
    sort_param="sf",
    query_param="q",
    select_param=None,
    count_page_size=10,
)

_SORT_DIRECTIONS = {"asc": "A", "a": "A", "desc": "D", "d": "D"}
_MAX_SORT_PARTS = 2

#: The API rejects page sizes under 10 with HTTP 400; ``first()`` must not
#: ask for a smaller page than this.
UKRIGTR_MIN_PAGE_SIZE = 10


class UkriGtrResource[E: BaseModel](Resource[E]):
    """Base client for Gateway to Research resources.

    Splits a ``sort`` request into the ``sf`` and ``so`` parameters: the
    field code comes first, and an optional trailing direction accepts
    ``asc``/``desc`` (or ``A``/``D``). ``sort="pro.sd desc"`` sends
    ``sf=pro.sd&so=D``; a bare ``sort="score"`` sends ``sf=score`` only.
    """

    #: ``0`` disables ``batch_get``. The API has no query that returns many
    #: records by id: the ``id`` query parameter is documented nowhere in
    #: ``/configs`` and upstream ignores it, so a batch request would fetch
    #: unrelated records and silently return the wrong result.
    batch_size = 0

    dialect = UKRIGTR_DIALECT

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
        params: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        if page_size is not None and page_size < UKRIGTR_MIN_PAGE_SIZE:
            raise ConfigurationError(
                f"page_size must be >= {UKRIGTR_MIN_PAGE_SIZE}, got {page_size}."
            )
        return super()._search_params(
            filters=filters,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            params=params,
        )

    def _format_sort(self, sort: str | Sequence[str]) -> dict[str, str]:
        """Convert a sort request into the ``sf`` and ``so`` parameters."""
        text = sort if isinstance(sort, str) else " ".join(sort)
        parts = text.split()
        if not parts or len(parts) > _MAX_SORT_PARTS:
            raise ConfigurationError(
                f"{type(self).__name__} takes sort as '<field code> [asc|desc]', "
                f"got {sort!r}."
            )
        params = {"sf": parts[0]}
        if len(parts) == _MAX_SORT_PARTS:
            direction = _SORT_DIRECTIONS.get(parts[1].lower())
            if direction is None:
                raise ConfigurationError(
                    f"{type(self).__name__} accepts the sort directions "
                    f"'asc' and 'desc', got {parts[1]!r}."
                )
            params["so"] = direction
        return params

    async def first(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page_size: int | None = UKRIGTR_MIN_PAGE_SIZE,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> E | None:
        """Return the first matching entity, or ``None`` when there is none.

        Overrides the framework default of a 1-record page, which the API
        rejects with HTTP 400 (page sizes must be 10 to 100).
        """
        return await super().first(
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


__all__ = ["UKRIGTR_API_BASE_URL", "UKRIGTR_DIALECT", "UkriGtrResource", "sub_page"]


async def sub_page[E: BaseModel](
    client: BaseApiClient,
    path: str,
    model: type[E],
    *,
    query: str | None,
    sort: str | Sequence[str] | None,
    page: int | None,
    page_size: int | None,
    on_error: OnError,
    failures: list[ValidationError] | None,
    params: Mapping[str, Any] | None,
    unwrapper: Any = None,
) -> Page[E]:
    """Fetch one page of a sub-route (``projects/{id}/persons`` and friends)."""
    if "//" in path:
        raise ConfigurationError("Sub-route id must be a non-empty string.")
    resource: UkriGtrResource[E] = _BoundListResource(
        client, path, model, unwrapper=unwrapper
    )
    return await resource.search(
        query=query,
        sort=sort,
        page=page,
        page_size=page_size,
        on_error=on_error,
        failures=failures,
        params=params,
    )


class _BoundListResource[U: BaseModel](UkriGtrResource[U]):
    """Internal list client bound to one sub-route path."""

    dialect = UKRIGTR_DIALECT

    def __init__(
        self,
        client: BaseApiClient,
        path: str,
        model: type[U],
        *,
        unwrapper: Any = None,
    ) -> None:
        super().__init__(client)
        self.path = path
        self.model = model
        self._custom_unwrapper = unwrapper

    @property
    def _unwrapper(self) -> Any:
        if self._custom_unwrapper is not None:
            return self._custom_unwrapper
        return super()._unwrapper
