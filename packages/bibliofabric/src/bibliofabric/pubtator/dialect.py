"""Constants and the query dialect of the PubTator 3 API."""

from bibliofabric.paging import QueryDialect

#: Base URL of the PubTator 3 API.
PUBTATOR_API_BASE_URL = "https://www.ncbi.nlm.nih.gov/research/pubtator3-api"

#: Records per search page. The API fixes the size and ignores a
#: ``page_size`` parameter, so the dialect declares no page-size parameter.
SEARCH_PAGE_SIZE = 10

#: PMIDs fetched per ``publications/export/biocjson`` request. Upstream puts
#: no documented cap on the id list, and batches of 100 answer well within
#: the request timeout.
EXPORT_BATCH_SIZE = 100

#: Paging goes through the 1-based ``page`` parameter of ``/search/``.
PUBTATOR_SEARCH_DIALECT = QueryDialect(
    page_size_param=None,
    max_page_size=SEARCH_PAGE_SIZE,
    default_page_size=SEARCH_PAGE_SIZE,
    page_param="page",
    page_start=1,
    query_param="text",
)

__all__ = [
    "EXPORT_BATCH_SIZE",
    "PUBTATOR_API_BASE_URL",
    "PUBTATOR_SEARCH_DIALECT",
    "SEARCH_PAGE_SIZE",
]
