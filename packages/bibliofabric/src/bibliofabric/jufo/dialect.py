"""JUFO query dialect constants.

``JUFO_DIALECT`` tells bibliofabric how the JUFO REST API names its query
parameters. The resource base that consumes these constants lives in
:mod:`bibliofabric.jufo._async.resources` (its sync twin is generated from
it).
"""

from bibliofabric.paging import QueryDialect

#: Base URL of the JUFO REST API v1.1.
JUFO_API_BASE_URL = "https://jufo-rest.csc.fi/v1.1"

#: Path of the search route. One PHP script serves every lookup, whatever
#: the channel type.
ETSI_PATH = "etsi.php"

#: Path prefix of the single-channel route; the JUFO id follows it.
KANAVA_PATH = "kanava"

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
