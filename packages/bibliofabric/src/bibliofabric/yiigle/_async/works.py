"""Client for the Yiigle literature search route."""

from collections.abc import Mapping
from typing import Any

from pydantic import RootModel

from bibliofabric import unsupported_operation
from bibliofabric.exceptions import APIError, validate_model

from ..dialect import YIIGLE_SEARCH_PATH
from ..models import YiigleArticle
from .resources import YiigleResource


class YiigleFacets(RootModel[dict[str, dict[str, int]]]):
    """Facet counts keyed ``<field>_terms`` with term-to-count maps."""


class WorksResource(YiigleResource[YiigleArticle]):
    """Client for the ``apiVue/search/searchList`` route: article records.

    The route answers one page of articles for a word query. :meth:`search`
    and :meth:`first` run it; :meth:`count` reads ``searchTotal`` of a
    one-row page; :meth:`facets` asks the same route for facet counts
    instead of records. Yiigle has no record-by-id route, so :meth:`get`
    and :meth:`exists` refuse to run; open the article's ``url`` in a
    browser instead.
    """

    path = YIIGLE_SEARCH_PATH
    model = YiigleArticle
    batch_size = 0

    get = unsupported_operation(
        "get",
        use="search() with a word query; Yiigle has no JSON record route, "
        "so open the article url in a browser instead",
    )
    exists = unsupported_operation("exists", use="search() with a query")

    async def facets(
        self,
        query: str,
        *,
        page: int | None = None,
        page_size: int | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> dict[str, dict[str, int]]:
        """Return the facet counts the search engine computed for ``query``.

        The route answers ``isAggregations: "Y"`` with an empty record
        list and an ``aggregations`` map keyed ``<field>_terms`` (for
        example ``docType_terms`` or ``artPubYear_terms``), each a
        term-to-count map. Terms after a ``NOT`` and alternatives after an
        ``OR`` do not reach the engine; see :meth:`search`.

        Raises:
            ValidationError: The aggregations map has an unexpected shape.
            APIError: The answer carries a non-200 code.
        """
        body = self._build_search_body(
            self._search_params(
                filters=None,
                query=query,
                sort=None,
                select=None,
                page=page,
                page_size=page_size,
                cursor=None,
                params={"isAggregations": "Y", **(params or {})},
            )
        )
        body["isAggregations"] = "Y"
        response = await self._client.request("POST", self.path, json=body, retry=True)
        payload = self._client._parse_body(response)
        result = self._unwrapper.meta(payload)
        aggregations = result.get("aggregations")
        if not isinstance(aggregations, dict):
            raise APIError("Yiigle answer has no aggregations map", body=result)
        return validate_model(
            YiigleFacets, aggregations, request=response.request, response=response
        ).root


__all__ = ["WorksResource", "YiigleFacets"]
