"""Constants and the query dialect of the EBI Ontology Lookup Service 4."""

from bibliofabric.paging import QueryDialect

#: Base URL of the OLS4 API (the UI lives at ``https://www.ebi.ac.uk/ols4``,
#: every JSON route under ``/api``).
OLS_API_BASE_URL = "https://www.ebi.ac.uk/ols4"

#: Path of the Solr-backed search route.
OLS_SEARCH_PATH = "api/search"

#: Path of the select (autocomplete) route.
OLS_SELECT_PATH = "api/select"

#: The search and select routes are Solr queries; the dialect names the
#: parameters the client itself sends. OLS4 pages with ``start``, which the
#: client does not expose: one call answers up to ``rows`` hits.
OLS_DIALECT = QueryDialect(
    page_size_param="rows",
    max_page_size=500,
    page_param=None,
    offset_param=None,
    cursor_param=None,
    sort_param=None,
    query_param="q",
    select_param=None,
)

__all__ = [
    "OLS_API_BASE_URL",
    "OLS_DIALECT",
    "OLS_SEARCH_PATH",
    "OLS_SELECT_PATH",
]
