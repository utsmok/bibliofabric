"""NASA ADS query dialect constants.

``NASADS_DIALECT`` tells bibliofabric how NASA ADS names its query
parameters. The resource-client base that consumes these constants lives in
:mod:`bibliofabric.nasads._async.resources` (its sync twin is generated from
it).

Behavior notes:

- ``rows`` accepts 1 to 2,000; the API default is 10 and larger values are
  documented as capped at 2,000.
- Offset paging uses 0-based ``start``. Cursor paging uses Solr
  ``cursorMark`` (start value ``*``), which needs a stable ``sort`` and ends
  when the answer repeats the sent cursor as ``nextCursorMark``.
- Sorting is one string of ``<field> <asc|desc>`` (a space, not a colon).
  ``iterate()`` pages by cursor, so it always sends ``sort``; the caller
  must pass one.
"""

from bibliofabric.paging import QueryDialect

#: Base URL of the NASA ADS API.
NASADS_API_BASE_URL = "https://api.adsabs.harvard.edu/v1"

#: Maximum ``rows`` per search or bigquery page.
NASADS_MAX_PAGE_SIZE = 2_000

#: Most bibcodes one bigquery or export request accepts.
MAX_BIBCODES_PER_REQUEST = 2_000

#: Fields ``records.get()`` requests when the caller passes no ``select``.
#: The API default of ``fl=id`` returns only the internal id.
DEFAULT_SELECT_FIELDS = (
    "bibcode",
    "title",
    "author",
    "abstract",
    "doi",
    "pub",
    "pubdate",
    "keyword",
    "citation_count",
    "property",
    "identifier",
)

NASADS_DIALECT = QueryDialect(
    page_size_param="rows",
    max_page_size=NASADS_MAX_PAGE_SIZE,
    default_page_size=10,
    iterate_page_size=NASADS_MAX_PAGE_SIZE,
    count_page_size=1,
    page_param=None,
    offset_param="start",
    max_offset=None,
    cursor_param="cursorMark",
    cursor_start="*",
    sort_param="sort",
    query_param="q",
    select_param="fl",
)

__all__ = [
    "DEFAULT_SELECT_FIELDS",
    "MAX_BIBCODES_PER_REQUEST",
    "NASADS_API_BASE_URL",
    "NASADS_DIALECT",
    "NASADS_MAX_PAGE_SIZE",
]
