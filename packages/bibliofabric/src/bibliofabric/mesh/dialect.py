"""Constants and the query dialect of the MeSH RDF API."""

from bibliofabric.paging import QueryDialect

#: Base URL of the MeSH RDF web services.
MESH_BASE_URL = "https://id.nlm.nih.gov/mesh"

#: The lookup routes cap every ``limit`` parameter at 50 hits.
LOOKUP_LIMIT_MAX = 50

#: The SPARQL endpoint accepts at most 1000 SELECT rows per request.
SPARQL_LIMIT_MAX = 1000

#: The lookups return unpaged JSON arrays, so the dialect only guards the
#: record routes against field selection, which the API does not support.
MESH_DIALECT = QueryDialect()


__all__ = [
    "LOOKUP_LIMIT_MAX",
    "MESH_BASE_URL",
    "MESH_DIALECT",
    "SPARQL_LIMIT_MAX",
]
