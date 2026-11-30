"""Constants and the query dialect of the RAiD Federation API.

``RAID_DIALECT`` tells bibliofabric how the Federation API names its query
parameters and pages results. The resource-client base that consumes these
constants lives in :mod:`bibliofabric.raid._async.resources` (its sync twin
is generated from it).
"""

from bibliofabric.paging import QueryDialect

#: Base URL of the RAiD Federation API (production).
RAID_API_BASE_URL = "https://api.raid.org"

#: Base URL of the demo Federation API, which serves demo RAiD records.
RAID_DEMO_API_BASE_URL = "https://api.demo.raid.org"

#: Largest page size the API accepts. A larger ``limit`` is capped at 100
#: upstream, and ``pageInfo.limit`` reports the page size applied.
RAID_MAX_PAGE_SIZE = 100

#: Page size the API serves when the request sends no ``limit``.
RAID_DEFAULT_PAGE_SIZE = 25

#: Longest keyword query the ``q`` parameter accepts, in characters. A
#: longer ``q``, or one with an unbalanced double quote, is a 400 answer.
RAID_MAX_QUERY_CHARS = 200

RAID_DIALECT = QueryDialect(
    page_size_param="limit",
    max_page_size=RAID_MAX_PAGE_SIZE,
    default_page_size=RAID_DEFAULT_PAGE_SIZE,
    iterate_page_size=RAID_MAX_PAGE_SIZE,
    count_page_size=1,
    page_param=None,
    offset_param=None,
    cursor_param="cursor",
    cursor_start=None,
    sort_param=None,
    query_param="q",
    select_param=None,
)

__all__ = [
    "RAID_API_BASE_URL",
    "RAID_DEFAULT_PAGE_SIZE",
    "RAID_DEMO_API_BASE_URL",
    "RAID_DIALECT",
    "RAID_MAX_PAGE_SIZE",
    "RAID_MAX_QUERY_CHARS",
]
