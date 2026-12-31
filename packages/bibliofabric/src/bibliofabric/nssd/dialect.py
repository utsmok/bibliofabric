"""NSSD query dialect constants.

``NSSD_DIALECT`` tells bibliofabric how the NSSD search endpoint names its
form fields. The resource client that consumes these constants lives in
:mod:`bibliofabric.nssd._async.resources` (its sync twin is generated from
it).
"""

from bibliofabric.paging import QueryDialect

#: Base URL of the NSSD portal.
NSSD_API_BASE_URL = "https://www.ncpssd.cn"

#: Path of the search route. NSSD serves metadata through one POST route.
NSSD_SEARCH_PATH = "searchHandler/search"

#: Largest page size observed on the live endpoint (a request for 200 rows
#: answered 200 rows). NSSD documents no limit.
NSSD_MAX_PAGE_SIZE = 200

#: NSSD pages with ``pageNum`` starting at 1 and caps nothing in writing.
#: Sorting has known parameter names only inside the site UI, and unknown
#: ``sort`` values make the endpoint answer zero rows, so the dialect
#: leaves sort, select, and cursors unset and the resource rejects them.
NSSD_DIALECT = QueryDialect(
    page_param="pageNum",
    page_start=1,
    page_size_param="pageSize",
    max_page_size=NSSD_MAX_PAGE_SIZE,
    iterate_page_size=NSSD_MAX_PAGE_SIZE,
    query_param="search",
)

__all__ = [
    "NSSD_API_BASE_URL",
    "NSSD_DIALECT",
    "NSSD_MAX_PAGE_SIZE",
    "NSSD_SEARCH_PATH",
]
