"""DOAB query dialect constants.

The REST API is DSpace's legacy REST search: the query string carries
Solr-style field clauses, ``sort`` takes ``field|asc`` spellings, and
paging walks ``limit`` and ``offset``.
"""

from bibliofabric.paging import QueryDialect

#: Base URL of the DOAB REST API.
DOAB_REST_BASE_URL = "https://directory.doabooks.org/rest"

#: OAI-PMH endpoint path below the repository host. ``DoabClient.oai``
#: joins it onto the origin of the client's ``base_url``, so the default
#: REST base yields ``https://directory.doabooks.org/oai/request``
#: (``DOAB_OAI_BASE_URL``).
DOAB_OAI_PATH = "/oai/request"

#: Base URL of the OAI-PMH endpoint of the same repository; documents the
#: default that the client derives from the REST base URL above.
DOAB_OAI_BASE_URL = "https://directory.doabooks.org/oai/request"

#: Largest ``limit`` the search route answers; larger requests can exceed
#: the API timeout (third-party clients cap at 100).
DOAB_MAX_PAGE_SIZE = 100

#: Sort fields the repository publishes; other indexed fields sort too.
#: Date fields need the ``_dt`` suffix (``dc.date.issued_dt``), title
#: sorts use ``dc.title_sort``.
DOAB_SORT_FIELDS = frozenset(
    {"dc.title_sort", "dc.date.issued_dt", "dc.date.accessioned_dt", "score"}
)

DOAB_DIALECT = QueryDialect(
    query_param="query",
    sort_param="sort",
    page_size_param="limit",
    offset_param="offset",
    max_page_size=DOAB_MAX_PAGE_SIZE,
    default_page_size=25,
    iterate_page_size=DOAB_MAX_PAGE_SIZE,
)


__all__ = [
    "DOAB_DIALECT",
    "DOAB_MAX_PAGE_SIZE",
    "DOAB_OAI_BASE_URL",
    "DOAB_OAI_PATH",
    "DOAB_REST_BASE_URL",
    "DOAB_SORT_FIELDS",
]
