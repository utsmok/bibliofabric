"""JUFO query dialect constants.

``JUFO_DIALECT`` tells bibliofabric how the JUFO REST API names its query
parameters. The resource base that consumes these constants lives in
:mod:`bibliofabric.jufo._async.resources` (its sync twin is generated from
it).
"""

from bibliofabric.paging import QueryDialect

#: Base URL of the JUFO REST API host. Every route path carries its own
#: version prefix, so the v1.1 and v2 routes share one client.
JUFO_API_BASE_URL = "https://jufo-rest.csc.fi"

#: Path of the v1.1 search route. One PHP script serves every lookup,
#: whatever the channel type.
ETSI_PATH = "v1.1/etsi.php"

#: Path prefix of the v1.1 single-channel route; the JUFO id follows it.
KANAVA_PATH = "v1.1/kanava"

#: Path of the v2 search route.
JUFO_V2_SEARCH_PATH = "v2.0/search"

#: Path prefix of the v2 single-channel route; the JUFO id follows it.
JUFO_V2_CHANNEL_PATH = "v2.0/channel"

#: Value of the ``tyyppi`` parameter for journals and series.
TYPE_JOURNAL = "1"

#: Value of the ``tyyppi`` parameter for book publishers.
TYPE_BOOK_PUBLISHER = "2"

#: Value of the ``tyyppi`` parameter for conferences.
TYPE_CONFERENCE = "3"

#: The search route pages no results; every answer carries at most this
#: many hits, and an answer without criteria carries the first 100 of the
#: whole database.
SEARCH_RESULT_CAP = 100

JUFO_DIALECT = QueryDialect(
    page_size_param=None,
    page_param=None,
    offset_param=None,
    cursor_param=None,
    sort_param=None,
    query_param="nimi",
    select_param=None,
)

#: The v2 search route pages with the OpenSearch-style ``_size`` (page size,
#: the server clamps it at 100) and ``_from`` (zero-based offset) parameters
#: and reads the name search from ``name``. It reports no totals, sorting,
#: or field selection.
JUFO_V2_DIALECT = QueryDialect(
    page_size_param="_size",
    max_page_size=100,
    default_page_size=10,
    iterate_page_size=100,
    offset_param="_from",
    query_param="name",
)
