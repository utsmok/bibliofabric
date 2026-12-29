"""The PANGAEA search index.

``https://ws.pangaea.de/es/pangaea/panmd/_search`` is the Elasticsearch
instance behind the PANGAEA search engine. A request is a POST whose JSON
body carries the Lucene ``query_string``, the window (``from`` and
``size``), and any other Elasticsearch body key a caller passes. The index
also holds records that are not yet published; ``sp-dataStatus:4`` keeps a
query to the published ones.
"""

from collections.abc import Mapping
from typing import Any

from bibliofabric import Resource, unsupported_operation

from ...dialect import PANGAEA_SEARCH_URL, SEARCH_DIALECT
from ...models import PangaeaSearchHit
from ...unwrapper import PangaeaSearchUnwrapper


class MetadataResource(Resource[PangaeaSearchHit]):
    """The search index over the dataset metadata.

    ``search()`` returns one page of hits for a Lucene query, ``iterate()``
    walks the result window, and ``count()`` returns the total. The index
    serves ``from + size`` up to 10,000; deeper than that a query raises.
    There is no route per id here: ``get``, ``exists``, and ``batch_get``
    raise, and ``client.datasets.get()`` reads one dataset.
    """

    path = PANGAEA_SEARCH_URL
    model = PangaeaSearchHit
    dialect = SEARCH_DIALECT
    search_method = "POST"
    batch_size = 0

    get = unsupported_operation("get", use="client.datasets.get()")
    exists = unsupported_operation("exists", use="client.datasets.exists()")
    batch_get = unsupported_operation("batch_get", use="client.datasets.get() per id")

    @property
    def _unwrapper(self) -> PangaeaSearchUnwrapper:
        """The search index speaks Elasticsearch; the DOI landing speaks JSON-LD."""
        return PangaeaSearchUnwrapper()

    def _build_search_body(self, query_params: Mapping[str, Any]) -> Any:
        """Return the Elasticsearch body of one search.

        ``q`` becomes ``query.query_string.query`` (``match_all`` when no
        query came), ``size`` and ``from`` are the window, and every other
        key of ``query_params`` (caller extras passed as ``params=``) lands
        at the top level of the body, so ``sort``, ``aggs``, or a different
        ``_source`` go through unchanged. The full ``xml`` document of a
        hit is left out of ``_source`` unless a caller asks for it; the
        ``xml-thumb`` carries what the hit model reads.
        """
        body: dict[str, Any] = {
            key: value
            for key, value in query_params.items()
            if key not in {"q", "size", "from"}
        }
        body.setdefault("_source", {"excludes": ["xml"]})
        query = query_params.get("q")
        body["query"] = (
            {"query_string": {"query": query}} if query else {"match_all": {}}
        )
        body["size"] = query_params.get("size", self.dialect.default_page_size)
        body["from"] = query_params.get("from", 0)
        return body


__all__ = ["MetadataResource"]
