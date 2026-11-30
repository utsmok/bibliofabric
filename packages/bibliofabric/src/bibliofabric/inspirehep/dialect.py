"""INSPIRE-HEP query dialect constants.

``INSPIREHEP_DIALECT`` tells bibliofabric how INSPIRE names its query
parameters. The resource base that consumes these constants lives in
:mod:`bibliofabric.inspirehep._async.resources` (its sync twin is generated
from it).
"""

from bibliofabric.paging import QueryDialect

#: Base URL of the INSPIRE-HEP API.
INSPIREHEP_API_BASE_URL = "https://inspirehep.net/api"

#: INSPIRE caps ``size`` at 1000 results per page; a larger value answers
#: HTTP 400 ``Maximum search page size of `1000` results exceeded.``.
MAX_PAGE_SIZE = 1000

#: INSPIRE answers HTTP 400 ``Maximum number of 10000 results have been
#: reached.`` when a search window passes record 10000, so the deepest
#: reachable offset is 9999.
MAX_OFFSET = 9999

#: Records ``iterate()`` fetches per page when the caller passes none.
ITERATE_PAGE_SIZE = 100

#: Sort orders INSPIRE documents, per collection. Other collections accept
#: ``sort`` but document no named orders; an unknown order is ignored.
SORT_ORDERS: dict[str, frozenset[str]] = {
    "literature": frozenset({"mostrecent", "mostcited"}),
    "jobs": frozenset({"mostrecent", "deadline"}),
    "conferences": frozenset({"dateasc", "datedesc"}),
    "seminars": frozenset({"dateasc", "datedesc"}),
}

#: Bibliography formats INSPIRE renders for literature records, and the
#: ``format=`` values that request them.
LITERATURE_FORMATS = frozenset(
    {"json", "json-expanded", "bibtex", "latex-eu", "latex-us", "cv"}
)

INSPIREHEP_DIALECT = QueryDialect(
    page_size_param="size",
    max_page_size=MAX_PAGE_SIZE,
    default_page_size=25,
    iterate_page_size=ITERATE_PAGE_SIZE,
    page_param="page",
    page_start=1,
    max_offset=MAX_OFFSET,
    sort_param="sort",
    query_param="q",
    select_param="fields",
)

__all__ = [
    "INSPIREHEP_API_BASE_URL",
    "INSPIREHEP_DIALECT",
    "ITERATE_PAGE_SIZE",
    "LITERATURE_FORMATS",
    "MAX_OFFSET",
    "MAX_PAGE_SIZE",
    "SORT_ORDERS",
]
