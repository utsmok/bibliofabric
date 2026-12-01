"""Client for the Dataverse search endpoint."""

from collections.abc import Callable, Mapping, Sequence
from typing import Any, override

from pydantic import BaseModel

from bibliofabric import OnError, unsupported_operation
from bibliofabric.exceptions import ConfigurationError, ValidationError
from bibliofabric.paging import Page

from ..dialect import SEARCH_TYPES
from ..models import SearchResult
from .resources import DataverseResource


class SearchResource(DataverseResource[SearchResult]):
    """Client for the ``/search`` endpoint.

    ``q`` is the query string; ``*`` matches everything. The ``type``,
    ``subtree``, ``fq``, and ``metadata_fields`` arguments accept one
    value or a sequence and travel as repeated query parameters. ``sort``
    reads ``"field"`` or ``"field:asc|desc"`` over ``name``, ``date``, and
    ``score``. ``page`` is the zero-based ``start`` offset and
    ``page_size`` maps to ``per_page``. :attr:`Page.meta` carries the
    facet counts of the answer when the query passed
    ``show_facets=True``.
    """

    path = "search"
    model = SearchResult
    batch_size = 0

    get = unsupported_operation(
        "get", use="client.datasets.get() or client.files.get()"
    )
    exists = unsupported_operation(
        "exists", use="client.datasets.exists() or client.files.exists()"
    )

    @staticmethod
    def _merge_search_params(
        params: Mapping[str, Any] | None,
        *,
        type: Sequence[str] | None,
        subtree: Sequence[str] | None,
        fq: Sequence[str] | None,
        metadata_fields: Sequence[str] | None,
        show_facets: bool | None,
        show_relevance: bool | None,
        show_entity_ids: bool | None,
        show_type_counts: bool | None,
        show_collections: bool | None,
    ) -> dict[str, Any]:
        """Merge the search-only arguments into ``params``."""
        merged: dict[str, Any] = dict(params) if params else {}

        def add(key: str, value: Sequence[str] | str | None) -> None:
            if value is None:
                return
            merged[key] = [value] if isinstance(value, str) else list(value)

        add("type", type)
        add("subtree", subtree)
        add("fq", fq)
        add("metadata_fields", metadata_fields)
        if type is not None:
            values = [type] if isinstance(type, str) else list(type)
            unknown = sorted(set(values) - SEARCH_TYPES)
            if unknown:
                raise ConfigurationError(
                    f"type must be one of {sorted(SEARCH_TYPES)}, got {unknown[0]!r}."
                )
        for key, value in (
            ("show_facets", show_facets),
            ("show_relevance", show_relevance),
            ("show_entity_ids", show_entity_ids),
            ("show_type_counts", show_type_counts),
            ("show_collections", show_collections),
        ):
            if value is not None:
                merged[key] = "true" if value else "false"
        return merged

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
        type: Sequence[str] | str | None = None,
        subtree: Sequence[str] | str | None = None,
        fq: Sequence[str] | str | None = None,
        metadata_fields: Sequence[str] | str | None = None,
        show_facets: bool | None = None,
        show_relevance: bool | None = None,
        show_entity_ids: bool | None = None,
        show_type_counts: bool | None = None,
        show_collections: bool | None = None,
    ) -> Page[SearchResult]:
        """Fetch one page of search results.

        The dataverse, dataset, and file results share one item shape;
        each type fills a different subset of
        :class:`bibliofabric.dataverse.SearchResult`.
        """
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
            params=self._merge_search_params(
                params,
                type=type,
                subtree=subtree,
                fq=fq,
                metadata_fields=metadata_fields,
                show_facets=show_facets,
                show_relevance=show_relevance,
                show_entity_ids=show_entity_ids,
                show_type_counts=show_type_counts,
                show_collections=show_collections,
            ),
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
        type: Sequence[str] | str | None = None,
        subtree: Sequence[str] | str | None = None,
        fq: Sequence[str] | str | None = None,
        metadata_fields: Sequence[str] | str | None = None,
        show_facets: bool | None = None,
        show_relevance: bool | None = None,
        show_entity_ids: bool | None = None,
        show_type_counts: bool | None = None,
        show_collections: bool | None = None,
    ) -> Any:
        """Iterate over every matching item, page by page.

        Accepts the same arguments as :meth:`search`. Iteration stops at
        ``limit``, on an empty page, or when ``total_count`` records were
        seen. Deep paging past 10,000 answers HTTP 400 upstream.
        """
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
            params=self._merge_search_params(
                params,
                type=type,
                subtree=subtree,
                fq=fq,
                metadata_fields=metadata_fields,
                show_facets=show_facets,
                show_relevance=show_relevance,
                show_entity_ids=show_entity_ids,
                show_type_counts=show_type_counts,
                show_collections=show_collections,
            ),
        )

    @override
    async def collect(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        limit: int | None = None,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
        params: Mapping[str, Any] | None = None,
        type: Sequence[str] | str | None = None,
        subtree: Sequence[str] | str | None = None,
        fq: Sequence[str] | str | None = None,
        metadata_fields: Sequence[str] | str | None = None,
        show_facets: bool | None = None,
        show_relevance: bool | None = None,
        show_entity_ids: bool | None = None,
        show_type_counts: bool | None = None,
        show_collections: bool | None = None,
    ) -> list[SearchResult]:
        """Collect ``iterate()`` output into a list, optionally bounded."""
        return await super().collect(
            filters,
            limit=limit,
            query=query,
            sort=sort,
            select=select,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            on_page=on_page,
            params=self._merge_search_params(
                params,
                type=type,
                subtree=subtree,
                fq=fq,
                metadata_fields=metadata_fields,
                show_facets=show_facets,
                show_relevance=show_relevance,
                show_entity_ids=show_entity_ids,
                show_type_counts=show_type_counts,
                show_collections=show_collections,
            ),
        )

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
        type: Sequence[str] | str | None = None,
        subtree: Sequence[str] | str | None = None,
        fq: Sequence[str] | str | None = None,
        metadata_fields: Sequence[str] | str | None = None,
        show_facets: bool | None = None,
        show_relevance: bool | None = None,
        show_entity_ids: bool | None = None,
        show_type_counts: bool | None = None,
        show_collections: bool | None = None,
    ) -> SearchResult | None:
        """Return the first matching item, or ``None`` when there is none."""
        return await super().first(
            filters,
            query=query,
            sort=sort,
            select=select,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=self._merge_search_params(
                params,
                type=type,
                subtree=subtree,
                fq=fq,
                metadata_fields=metadata_fields,
                show_facets=show_facets,
                show_relevance=show_relevance,
                show_entity_ids=show_entity_ids,
                show_type_counts=show_type_counts,
                show_collections=show_collections,
            ),
        )

    @override
    async def count(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        params: Mapping[str, Any] | None = None,
        type: Sequence[str] | str | None = None,
        subtree: Sequence[str] | str | None = None,
        fq: Sequence[str] | str | None = None,
    ) -> int:
        """Return ``total_count`` of the query."""
        return await super().count(
            filters,
            query=query,
            params=self._merge_search_params(
                params,
                type=type,
                subtree=subtree,
                fq=fq,
                metadata_fields=None,
                show_facets=None,
                show_relevance=None,
                show_entity_ids=None,
                show_type_counts=None,
                show_collections=None,
            ),
        )


__all__ = ["SearchResource"]
