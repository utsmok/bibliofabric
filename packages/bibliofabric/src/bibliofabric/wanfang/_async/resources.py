"""Resource base shared by the Wanfang resources.

The open search API reads JSON bodies on two POST routes: a search
(``openwanfang/getQuery``) with a PQ expression, filters, returned fields,
a nested sort object, and an offset window; and a document detail
(``openwanfang/getDoc``) with a collection and an id. The resource turns
every list call into the search body and keeps collections and returned
fields overridable through ``params=``.
"""

from collections.abc import Mapping, Sequence
from typing import Any, override

from pydantic import BaseModel

from bibliofabric import ConfigurationError, Resource

from ..dialect import DEFAULT_COLLECTIONS, DEFAULT_RETURNED_FIELDS, WANFANG_DIALECT
from ..models import WanfangFilters


def sort_request(sort: str | Sequence[str]) -> dict[str, Any]:
    """Build the nested ``sort`` object of the API.

    ``"CitedCount:desc"`` and ``"CitedCount"`` (descending by default)
    become one ``sorts`` entry; a sequence orders by several fields.
    """
    items = [sort] if isinstance(sort, str) else list(sort)
    if not items:
        raise ConfigurationError("sort must name a field, got an empty value.")
    entries: list[dict[str, str]] = []
    for item in items:
        field, _, order = item.partition(":")
        if not field:
            raise ConfigurationError(f"sort must name a field, got {item!r}.")
        order = (order or "desc").upper()
        if order not in ("ASC", "DESC"):
            raise ConfigurationError(f"sort order must be asc or desc, got {order!r}.")
        entries.append({"by": field, "order": order})
    return {"sorts": entries}


class WanfangResource[E: BaseModel](Resource[E]):
    """Base client for Wanfang resources: PQ search bodies and filters."""

    dialect = WANFANG_DIALECT
    search_method = "POST"

    @override
    def _build_filter_params(
        self, filters: BaseModel | Mapping[str, Any] | None
    ) -> dict[str, Any]:
        """Serialize filters as the API's ``filters`` array.

        A :class:`bibliofabric.wanfang.WanfangFilters` model dumps as the
        array itself; a plain mapping maps each key to one filter. Every
        other model raises, because the API carries no other filter
        vocabulary.
        """
        if filters is None:
            return {}
        if isinstance(filters, WanfangFilters):
            entries = [entry.model_dump(mode="json") for entry in filters.filters]
        elif isinstance(filters, Mapping):
            entries = [
                {"field": field, "value": str(value)}
                for field, value in filters.items()
                if value is not None
            ]
        else:
            raise ConfigurationError(
                f"{type(self).__name__} filters take WanfangFilters or a "
                f"mapping, got {type(filters).__name__}."
            )
        return {"filters": entries}

    @override
    def _default_params(self) -> Mapping[str, Any]:
        """The collections and returned fields one search carries by default.

        Caller ``params=`` overrides both keys.
        """
        return {
            "collections": list(DEFAULT_COLLECTIONS),
            "returned_fields": list(DEFAULT_RETURNED_FIELDS),
        }

    @override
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
        """Build the search body; a PQ query expression is required.

        ``select=`` becomes the ``returned_fields`` array (the framework
        default would comma-join it), and ``sort=`` becomes the nested
        ``sort`` object built by :func:`sort_request`.
        """
        if query is None:
            raise ConfigurationError(
                f"{type(self).__name__} needs query=: pass a PQ expression, "
                "for example 数字治理 AND 年份:[2020 TO 2024]."
            )
        body = super()._search_params(
            filters=filters,
            query=query,
            sort=None,
            select=None,
            page=page,
            page_size=page_size,
            cursor=cursor,
            params=params,
        )
        if select:
            body["returned_fields"] = list(select)
        if sort is not None:
            body["sort"] = sort_request(sort)
        return body

    @override
    def _build_batch_params(self, field: str, values: Sequence[str]) -> dict[str, Any]:
        """Join one chunk of ids into a PQ ``Id`` disjunction.

        The search route has no id parameter; the PQ expression
        ``Id:(v1 OR v2)`` fetches a set in one request. The syntax
        follows the published filter examples and is verified against a
        live key only by luck of the reader: PaperSeek never batches.
        """
        if field not in ("Id", "id"):
            raise ConfigurationError(
                f"{type(self).__name__} batches by 'Id' only, got {field!r}."
            )
        joined = " OR ".join(
            str(value).replace("(", " ").replace(")", " ").strip() for value in values
        )
        return {"query": f"Id:({joined})"}


__all__ = ["WanfangResource", "sort_request"]
