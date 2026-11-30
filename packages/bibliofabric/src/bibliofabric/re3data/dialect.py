"""re3data API v40 constants.

The v40 API serves the re3data Metadata Schema 4.0 and is the only API
version whose list route accepts filters. The legacy ``/api/v1/`` and
``/api/beta/`` versions serve the schema 2.2 format; ``/api/v1/repositories``
ignores query parameters and ``/api/beta/repositories`` answers HTTP 500
without a filter.
"""

from bibliofabric.paging import QueryDialect

#: Base URL of the re3data API, schema 4.0.
RE3DATA_API_BASE_URL = "https://www.re3data.org/api/v40"

#: The list route takes no paging parameters: every matching repository is
#: served in one response. ``query`` is the only parameter the base
#: ``Resource`` search pipeline knows; the array filters travel through the
#: filter model.
RE3DATA_DIALECT = QueryDialect(query_param="query")

__all__ = [
    "RE3DATA_API_BASE_URL",
    "RE3DATA_DIALECT",
]
