"""Constants of the BASE client: host, route, and the search dialect."""

from bibliofabric.paging import QueryDialect

#: Base URL of the BASE HTTP interface host. The interface itself is a
#: single script under ``/cgi-bin/``; ``func`` selects the method.
BASE_API_BASE_URL = "https://api.base-search.net"

#: The path of the ``BaseHttpSearchInterface.fcgi`` script, relative to
#: :data:`BASE_API_BASE_URL`.
BASE_SEARCH_PATH = "/cgi-bin/BaseHttpSearchInterface.fcgi"

#: Search pages by ``offset``. ``hits`` accepts at most 125 records per
#: response, and ``offset`` tops out at 999, so one query reaches roughly
#: the first 1000 records of a result set. ``count()`` sends ``hits=0``,
#: which the interface documents as a valid page size.
BASE_DIALECT = QueryDialect(
    page_size_param="hits",
    max_page_size=125,
    default_page_size=10,
    iterate_page_size=125,
    count_page_size=0,
    page_param=None,
    offset_param="offset",
    max_offset=999,
    cursor_param=None,
    sort_param="sortby",
    query_param="query",
    select_param="fields",
)

#: The fields the Interface Guide marks as sortable. A sort order is
#: ``<field> asc|desc``; without ``sortby`` the interface sorts by relevance.
SORT_FIELDS = frozenset({"dchdate", "dccreator", "dctitle", "dcoa", "dcyear"})

#: The fields the Interface Guide marks as facet fields; they are valid
#: keys for the ``filters`` mapping (sent as ``f_<field>``) and for the
#: ``facets`` parameter.
FACET_FIELDS = frozenset(
    {
        "dccollection",
        "dccontenttype",
        "dcsubject",
        "dcdeweyhuns",
        "dcdeweytens",
        "dcdeweyones",
        "dclang",
        "dcoa",
        "dcperson",
        "dcrightsnorm",
        "dctypenorm",
        "dcyear",
    }
)

__all__ = [
    "BASE_API_BASE_URL",
    "BASE_DIALECT",
    "BASE_SEARCH_PATH",
    "FACET_FIELDS",
    "SORT_FIELDS",
]
