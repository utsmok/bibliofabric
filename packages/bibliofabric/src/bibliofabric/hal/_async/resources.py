"""Shared constants, query dialects, and the resource base of the HAL client."""

from collections.abc import AsyncIterator, Callable, Mapping, Sequence
from typing import Any, ClassVar, override

from pydantic import BaseModel

from bibliofabric import OnError, Resource
from bibliofabric.exceptions import ConfigurationError, ValidationError
from bibliofabric.paging import Page, QueryDialect

from ..filters import DocumentFilters, fq_clauses, serialize_document_filters

#: Base URL of the HAL search and referential API.
HAL_API_BASE_URL = "https://api.archives-ouvertes.fr"

#: Default cursor sort for ``iterate()``; Solr rejects ``cursorMark`` without
#: a sort on the unique key (``docid``).
DEFAULT_CURSOR_SORT = "docid asc"

#: Search pages with Solr ``cursorMark`` tokens. ``rows`` answers at most
#: 10000 records (the live API silently caps larger values); ``nextCursorMark``
#: repeats unchanged once the list is exhausted. Offset paging with ``start``
#: has no hard upstream cap, but HAL recommends cursors for deep walks.
HAL_DIALECT = QueryDialect(
    page_size_param="rows",
    max_page_size=10000,
    default_page_size=30,
    iterate_page_size=500,
    count_page_size=0,
    page_param=None,
    offset_param="start",
    max_offset=None,
    cursor_param="cursorMark",
    cursor_start="*",
    sort_param="sort",
    query_param="q",
    select_param="fl",
)

#: The ``ref/instance`` index answers no ``docid`` field and rejects a cursor
#: sort, so it pages by ``start`` offset only.
HAL_INSTANCE_DIALECT = QueryDialect(
    page_size_param="rows",
    max_page_size=10000,
    default_page_size=30,
    iterate_page_size=500,
    count_page_size=0,
    page_param=None,
    offset_param="start",
    max_offset=None,
    cursor_param=None,
    sort_param="sort",
    query_param="q",
    select_param="fl",
)


class HalResource[E: BaseModel](Resource[E]):
    """Base client for HAL resources: ``wt=json`` and ``fq`` filters.

    Filter criteria become one ``fq`` parameter each (HAL ANDs them);
    sequence values OR inside parentheses. The default cursor sort for
    ``iterate()`` is ``docid asc``.
    """

    #: Solr fields sent as ``fl`` with every list request; a subclass that
    #: leaves this empty sends no ``fl`` and gets the upstream default
    #: (``docid`` and ``label_s`` on the document index).
    default_fields: ClassVar[tuple[str, ...]] = ()

    #: Model attribute that ``batch_get`` addresses when the caller keeps
    #: the core default ``field="id"``; HAL records key on ``docid``.
    batch_field: ClassVar[str] = "docid"

    @override
    def _record_keys(self, entity: E, field: str) -> list[str]:
        """Key records by ``batch_field`` when the caller keeps ``id``."""
        return super()._record_keys(
            entity, self.batch_field if field == "id" else field
        )

    @override
    def _build_batch_params(self, field: str, values: Sequence[str]) -> dict[str, str]:
        """OR the ids of one chunk into one quoted Solr query.

        Values are quoted because HAL ids carry dashes (``hal-03923934``,
        ``164005-0``) and DOIs carry slashes, which an unquoted OR group
        misparses. ``field`` is a model attribute name; it serializes under
        its Solr alias. An unknown name raises ``ConfigurationError``
        instead of a bare ``KeyError``.
        """
        field = self.batch_field if field == "id" else field
        if field not in self.model.model_fields:
            raise ConfigurationError(
                f"{type(self).__name__} cannot key a batch by {field!r}: "
                f"{self.model.__name__} declares "
                f"{sorted(self.model.model_fields)}."
            )
        alias = self.model.model_fields[field].alias or field
        quoted = " OR ".join(f'"{value}"' for value in values)
        return {"q": f"{alias}:({quoted})"}

    def _default_params(self) -> dict[str, str]:
        """Parameters sent with every request of this resource."""
        params = {"wt": "json"}
        if self.default_fields:
            params["fl"] = ",".join(self.default_fields)
        return params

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
        """Fetch one page; a cursor request without a sort gets ``docid asc``.

        Solr rejects ``cursorMark`` without a sort on the unique key, so the
        default cursor sort fills in for the caller.
        """
        if (
            cursor is not None
            and sort is None
            and self.dialect.cursor_param is not None
        ):
            sort = DEFAULT_CURSOR_SORT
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
        """Iterate over all matches; cursor walks sort on ``docid asc`` by default."""
        if sort is None and self.dialect.cursor_param is not None:
            sort = DEFAULT_CURSOR_SORT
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

    def _build_filter_params(
        self, filters: BaseModel | Mapping[str, Any] | None
    ) -> dict[str, str]:
        """Convert filter criteria into one ANDed ``fq`` parameter.

        HAL ANDs several ``fq`` parameters, so a single parameter holding the
        ANDed clauses filters identically.
        """
        if filters is None:
            return {}
        if isinstance(filters, DocumentFilters):
            return serialize_document_filters(filters)
        clauses = fq_clauses(filters)
        return {"fq": " AND ".join(clauses)} if clauses else {}


__all__ = [
    "DEFAULT_CURSOR_SORT",
    "HAL_API_BASE_URL",
    "HAL_DIALECT",
    "HAL_INSTANCE_DIALECT",
    "HalResource",
]
