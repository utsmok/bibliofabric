"""OAPEN query dialect constants.

The REST API is DSpace's legacy REST search: the query string carries
Solr-style field clauses, ``sort`` takes ``field|asc`` spellings, and
paging walks ``limit`` and ``offset``.
"""

from bibliofabric.paging import QueryDialect

#: Base URL of the OAPEN REST API.
OAPEN_REST_BASE_URL = "https://library.oapen.org/rest"

#: OAI-PMH endpoint path below the repository host. ``OapenClient.oai``
#: joins it onto the origin of the client's ``base_url``, so the default
#: REST base yields ``https://library.oapen.org/oai/request``
#: (``OAPEN_OAI_BASE_URL``).
OAPEN_OAI_PATH = "/oai/request"

#: Base URL of the OAI-PMH endpoint of the same repository; documents the
#: default that the client derives from the REST base URL above.
OAPEN_OAI_BASE_URL = "https://library.oapen.org/oai/request"

#: Largest ``limit`` the search route answers; larger requests can exceed
#: the API timeout (third-party clients cap at 100).
OAPEN_MAX_PAGE_SIZE = 100

#: Sort fields the repository publishes; other indexed fields sort too.
#: Date fields need the ``_dt`` suffix (``dc.date.issued_dt``), title
#: sorts use ``dc.title_sort``.
OAPEN_SORT_FIELDS = frozenset(
    {"dc.title_sort", "dc.date.issued_dt", "dc.date.accessioned_dt", "score"}
)

OAPEN_DIALECT = QueryDialect(
    query_param="query",
    sort_param="sort",
    page_size_param="limit",
    offset_param="offset",
    max_page_size=OAPEN_MAX_PAGE_SIZE,
    default_page_size=25,
    iterate_page_size=OAPEN_MAX_PAGE_SIZE,
)


__all__ = [
    "OAPEN_DIALECT",
    "OAPEN_MAX_PAGE_SIZE",
    "OAPEN_OAI_BASE_URL",
    "OAPEN_OAI_PATH",
    "OAPEN_REST_BASE_URL",
    "OAPEN_SORT_FIELDS",
]
