"""Resource base shared by the Yiigle resources.

The Yiigle platform serves literature metadata through one route,
``POST /apiVue/search/searchList``, which reads a JSON body. The body
mirrors what a GET search would send as the query string and adds two
constant keys: ``searchText`` (a mirror of ``queryString``) and
``isAggregations: "N"`` (``"Y"`` returns facet counts instead of
records).
"""

from collections.abc import Mapping, Sequence
from typing import Any, override

from pydantic import BaseModel

from bibliofabric import ConfigurationError, Resource

from ..dialect import YIIGLE_DIALECT
from ..terms import search_terms


class YiigleResource[E: BaseModel](Resource[E]):
    """Base client for Yiigle resources: JSON POST and reduced queries."""

    dialect = YIIGLE_DIALECT
    search_method = "POST"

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
        """Build the body keys, reducing the query and refusing extras.

        A ``None`` query raises, because Yiigle serves search results
        only. ``filters`` raises, because the endpoint has no filter
        fields and unknown body keys are silently dropped.
        """
        if query is None:
            raise ConfigurationError(
                f"{type(self).__name__} needs query=: Yiigle serves search "
                "results only."
            )
        if filters is not None:
            raise ConfigurationError(
                f"{type(self).__name__} does not support filters: the "
                "search endpoint has no filter fields."
            )
        return super()._search_params(
            filters=None,
            query=search_terms(query),
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            params=params,
        )

    @override
    def _build_search_body(self, query_params: Mapping[str, Any]) -> Any:
        """Mirror ``queryString`` into ``searchText`` and pin the mode.

        ``searchType`` stays ``"pt"`` (publications) and
        ``isAggregations`` stays ``"N"`` unless the caller overrides them
        through ``params=``.
        """
        body = dict(query_params)
        body.setdefault("searchType", "pt")
        body.setdefault("isAggregations", "N")
        body.setdefault("searchText", body.get("queryString", ""))
        return body


__all__ = ["YiigleResource"]
