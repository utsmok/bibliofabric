"""Wanfang query dialect constants.

``WANFANG_DIALECT`` tells bibliofabric how the open search API names its
JSON body keys. The resource client that consumes these constants lives in
:mod:`bibliofabric.wanfang._async.resources` (its sync twin is generated
from it).
"""

from bibliofabric.paging import QueryDialect

#: Base URL of the open search API. The published reference writes
#: ``http://api.wfdata.com``; the endpoint also serves HTTPS, which the
#: client uses.
WANFANG_API_BASE_URL = "https://api.wfdata.com"

#: Path of the query (search) route.
WANFANG_QUERY_PATH = "openwanfang/getQuery"

#: Path of the document detail route.
WANFANG_DOC_PATH = "openwanfang/getDoc"

#: Largest page size observed in the wild (PaperSeek requests 100); the
#: API reference defaults to 20 and recommends no more than 50.
WANFANG_MAX_PAGE_SIZE = 100

#: Deep paging stops at 5000 served records per query: PaperSeek observed
#: that a ``start`` at or beyond 5000 returns nothing. The dialect turns a
#: window past that boundary into a ``ConfigurationError`` instead of a
#: silent empty page.
WANFANG_MAX_WINDOW = 5000

#: The scholarly-works collections the client searches by default. The
#: platform serves more collections (patents, standards, laws, and so
#: on); pass ``params={"collections": [...]}`` to search them.
DEFAULT_COLLECTIONS = ("OpenPeriodicalChi", "OpenThesis", "OpenConference")

#: The fields one search request returns by default. Pass ``select=`` for
#: a custom list.
DEFAULT_RETURNED_FIELDS = (
    "Id",
    "Type",
    "Title",
    "Creator",
    "Abstract",
    "Keywords",
    "PublishYear",
    "PeriodicalTitle",
    "MeetingTitle",
    "OriginalOrganization",
    "Degree",
    "DOI",
    "ISSN",
    "Volum",
    "Issue",
    "Page",
    "CitedCount",
    "CorePeriodical",
)

#: Wanfang pages with a ``start`` offset and caps the served window. The
#: query travels in ``query`` as a PQ expression, ``select=`` fills the
#: ``returned_fields`` array (a JSON array, not a comma list), and
#: ``sort=`` becomes the nested ``sort`` object that the resource builds.
WANFANG_DIALECT = QueryDialect(
    offset_param="start",
    page_size_param="rows",
    max_page_size=WANFANG_MAX_PAGE_SIZE,
    iterate_page_size=50,
    window_cap=WANFANG_MAX_WINDOW,
    query_param="query",
    sort_param="sort",
    select_param="returned_fields",
)

__all__ = [
    "DEFAULT_COLLECTIONS",
    "DEFAULT_RETURNED_FIELDS",
    "WANFANG_API_BASE_URL",
    "WANFANG_DIALECT",
    "WANFANG_DOC_PATH",
    "WANFANG_MAX_PAGE_SIZE",
    "WANFANG_MAX_WINDOW",
    "WANFANG_QUERY_PATH",
]
