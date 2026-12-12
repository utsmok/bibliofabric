"""iCite query dialect constants.

``ICITE_DIALECT`` tells bibliofabric how iCite names its query parameters.
The resource-client base that consumes these constants lives in
:mod:`bibliofabric.icite._async.resources` (its sync twin is generated from
it).
"""

from bibliofabric.paging import QueryDialect

#: Base URL of the iCite API.
ICITE_API_BASE_URL = "https://icite.od.nih.gov/api"

#: Most PubMed ids one request may carry. iCite itself accepts larger lists,
#: but the gateway rejects request lines above about 4 KB with 413, and
#: 300 eight-digit ids stay near 2.7 KB even as PubMed ids grow past
#: 40 million.
ICITE_MAX_PMIDS_PER_REQUEST = 300

#: Path of the publications route.
ICITE_PUBS_PATH = "pubs"

#: iCite has no paging, no sorting, no field selection, and no query
#: parameter. ``max_page_size`` still caps ``batch_get`` chunks through
#: ``Resource._batch_chunk_cap``.
ICITE_DIALECT = QueryDialect(
    page_size_param=None,
    max_page_size=ICITE_MAX_PMIDS_PER_REQUEST,
    page_param=None,
    offset_param=None,
    cursor_param=None,
    sort_param=None,
    query_param=None,
    select_param=None,
)

__all__ = [
    "ICITE_API_BASE_URL",
    "ICITE_DIALECT",
    "ICITE_MAX_PMIDS_PER_REQUEST",
    "ICITE_PUBS_PATH",
]
