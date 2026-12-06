"""Client for the OpenAlex links endpoint."""

from collections.abc import AsyncIterator, Callable, Mapping, Sequence
from typing import Any

from pydantic import BaseModel

from bibliofabric import OnError, unsupported_operation
from bibliofabric.exceptions import ConfigurationError, ValidationError
from bibliofabric.paging import Page

from ..models import Link
from ..models.query import _NEW_LINK_TYPE_PREFIX, _OLD_LINK_TYPE_PREFIX
from .dialect import OpenAlexResource

_EDGE_HINT = "client.links.origin() or client.links.target()"


def _names_a_work(
    filters: BaseModel | Mapping[str, Any] | None,
    params: Mapping[str, Any] | None,
) -> bool:
    """Whether the query pins the list to one work (``filter=origin:/target:``).

    The ``/links`` route rejects list requests that name no work, so every
    generic read needs an ``origin`` or ``target`` value in ``filters`` (or
    a hand-built ``filter`` string in ``params``).
    """
    if isinstance(filters, BaseModel):
        present = set(filters.model_dump(exclude_none=True))
    elif isinstance(filters, Mapping):
        present = {key for key, value in filters.items() if value is not None}
    else:
        present = set()
    if present & {"origin", "target"}:
        return True
    raw = (params or {}).get("filter")
    return isinstance(raw, str) and ("origin:" in raw or "target:" in raw)


def _require_work_filter(
    filters: BaseModel | Mapping[str, Any] | None,
    params: Mapping[str, Any] | None,
) -> None:
    """Reject list reads that OpenAlex would answer with HTTP 400."""
    if not _names_a_work(filters, params):
        raise ConfigurationError(
            "The OpenAlex /links route rejects requests that do not name a "
            "work. Pass an origin or target filter (for example "
            "{'origin': 'W2741809807'}), or use origin() / target() to walk "
            "one direction of the graph."
        )


class LinksResource(OpenAlexResource[Link]):
    """Client for the ``/links`` endpoint.

    Typed one-hop edges between works, each labeled with a link type
    (``https://openalex.org/link-types/citation`` and the part-of link
    types). ``origin()`` lists the edges leaving a work, ``target()``
    the edges pointing at it; ``search``/``iterate``/``count`` serve raw
    ``filter=origin:``/``target:`` queries and require one of those filters.
    ``get``/``exists``/``batch_get`` and the aggregation helpers raise
    :class:`ConfigurationError` because ``/links`` has no by-id or
    aggregation form and its records carry no ``id``.
    """

    path = "links"
    model = Link

    get = unsupported_operation("get", use=_EDGE_HINT)
    exists = unsupported_operation("exists", use=_EDGE_HINT)
    batch_get = unsupported_operation("batch_get", use=_EDGE_HINT)
    group_by = unsupported_operation("group_by", use=_EDGE_HINT)
    iterate_group_by = unsupported_operation("iterate_group_by", use=_EDGE_HINT)
    sample = unsupported_operation("sample", use=_EDGE_HINT)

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
    ) -> Page[Link]:
        """Search link edges; the query must name a work.

        OpenAlex rejects ``/links`` requests without an ``origin`` or
        ``target`` filter, so this raises :class:`ConfigurationError` before
        sending one.
        """
        _require_work_filter(filters, params)
        return await super().search(
            filters,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    async def count(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> int:
        """Count link edges for one work (the query must name a work)."""
        _require_work_filter(filters, params)
        return await super().count(filters, query=query, params=params)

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
    ) -> AsyncIterator[Link]:
        """Iterate link edges for one work (the query must name a work)."""
        _require_work_filter(filters, params)
        return super().iterate(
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

    async def origin(
        self, work_id: str, *, limit: int = 100, link_type: str | None = None
    ) -> list[Link]:
        """Collect the edges leaving ``work_id`` (what it cites or contains).

        Fetches ``filter=origin:<id>`` with cursor paging, up to ``limit``
        edges. Ids normalize (bare ``W...`` or full URL). ``link_type``
        keeps one kind of edge (``citation``, ``subwork``, ``component``,
        ``data-series``, or ``review``); it accepts a short value or a
        full link-type URL. ``volume`` and ``part`` are the part-of
        kinds until OpenAlex's announced 2026-12-07 change replaces
        them with ``subwork`` and ``component``.
        """
        return await self.collect(
            self._edge_filters("origin", work_id, link_type), limit=limit
        )

    async def target(
        self, work_id: str, *, limit: int = 100, link_type: str | None = None
    ) -> list[Link]:
        """Collect the edges pointing at ``work_id`` (what cites or contains it).

        Fetches ``filter=target:<id>`` with cursor paging, up to ``limit``
        edges; heavily cited works need a small ``limit``. ``link_type``
        keeps one kind of edge, like ``origin()``.
        """
        return await self.collect(
            self._edge_filters("target", work_id, link_type), limit=limit
        )

    def _edge_filters(
        self, direction: str, work_id: str, link_type: str | None
    ) -> dict[str, str]:
        """Filter dict for one direction, optionally narrowed to one kind."""
        filters = {direction: self._normalize_id(work_id)}
        if link_type is not None:
            for prefix in (_NEW_LINK_TYPE_PREFIX, _OLD_LINK_TYPE_PREFIX):
                if link_type.startswith(prefix):
                    link_type = link_type[len(prefix) :]
                    break
            filters["link_type"] = link_type
        return filters
