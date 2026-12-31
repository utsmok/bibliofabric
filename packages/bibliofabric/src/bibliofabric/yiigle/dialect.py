"""Yiigle query dialect constants.

``YIIGLE_DIALECT`` tells bibliofabric how the Yiigle search endpoint names
its JSON body keys. The resource client that consumes these constants lives
in :mod:`bibliofabric.yiigle._async.resources` (its sync twin is generated
from it).
"""

from bibliofabric.paging import QueryDialect

#: Base URL of the Yiigle platform.
YIIGLE_API_BASE_URL = "https://www.yiigle.com"

#: Path of the search route. Yiigle serves metadata through one POST route.
YIIGLE_SEARCH_PATH = "apiVue/search/searchList"

#: Largest page size verified on the live endpoint (a request for 100 rows
#: answered 100 rows). The site's own pages request at most 50.
YIIGLE_MAX_PAGE_SIZE = 100

#: Yiigle pages with ``page`` starting at 1. The body key ``queryString``
#: carries the words to AND; ``searchText`` mirrors it and is filled by the
#: resource. No sort, no field selection, no cursors: the endpoint has
#: none of them.
YIIGLE_DIALECT = QueryDialect(
    page_param="page",
    page_start=1,
    page_size_param="pageSize",
    max_page_size=YIIGLE_MAX_PAGE_SIZE,
    iterate_page_size=50,
    query_param="queryString",
)

__all__ = [
    "YIIGLE_API_BASE_URL",
    "YIIGLE_DIALECT",
    "YIIGLE_MAX_PAGE_SIZE",
    "YIIGLE_SEARCH_PATH",
]
