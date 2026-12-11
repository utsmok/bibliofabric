"""Shared constants, the query dialect, and the resource base of the GTR client."""

from collections.abc import Mapping, Sequence
from typing import Any
from urllib.parse import quote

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
    min_page_size=10,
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


__all__ = ["UKRIGTR_API_BASE_URL", "UKRIGTR_DIALECT", "UkriGtrResource", "sub_page"]


def _quoted_id(id: str) -> str:
    """Quote one sub-route id; a blank id raises ``ConfigurationError``.

    Every sub-route builds its path through this helper, so the id is
    validated where the path is built and a blank id can never reach the
    wire as an empty path segment.
    """
    stripped = str(id).strip()
    if not stripped:
        raise ConfigurationError("Sub-route id must be a non-empty string.")
    return quote(stripped, safe="")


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
    """Fetch one page of a sub-route (``projects/{id}/persons`` and friends).

    The path arrives already quoted and validated by ``_quoted_id``.
    """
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
