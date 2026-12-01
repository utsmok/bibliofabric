"""NIH RePORTER query dialect constants.

``NIHREPORTER_DIALECT`` tells bibliofabric how NIH RePORTER v2 names its
paging parameters. The resource-client base that consumes these constants
lives in :mod:`bibliofabric.nihreporter._async.resources` (its sync twin is
generated from it).

Behavior notes:

- The default page size is 50; ``limit`` accepts 1 to 500. A larger
  ``limit`` is rejected with a 400.
- Offset paging only. ``offset`` is 0-based and capped per route: 9,999 on
  ``/v2/publications/search`` and 14,999 on ``/v2/projects/search``. The
  API also rejects an offset that exceeds the total record count of the
  query. There are no cursors.
- Sorting uses two payload keys, ``sort_field`` and ``sort_order``
  (``asc`` or ``desc``). The resource base splits a ``sort="field:desc"``
  argument into the two keys.
"""

from dataclasses import replace

from bibliofabric.paging import QueryDialect

#: Base URL of the NIH RePORTER API v2.
NIHREPORTER_API_BASE_URL = "https://api.reporter.nih.gov/v2"

#: Default records per page (the API's own default).
NIHREPORTER_PAGE_SIZE = 50

#: Maximum ``limit``; the API rejects larger values with a 400.
NIHREPORTER_MAX_PAGE_SIZE = 500

#: Page size ``iterate()`` uses; offset paging is depth-capped, so the
#: client walks as few pages as possible.
NIHREPORTER_ITERATE_PAGE_SIZE = NIHREPORTER_MAX_PAGE_SIZE

#: Highest ``offset`` the publications route accepts.
PUBLICATIONS_MAX_OFFSET = 9_999

#: Highest ``offset`` the projects route accepts.
PROJECTS_MAX_OFFSET = 14_999

#: Top-level payload keys that stay outside ``criteria``. Everything else a
#: search sends is a criterion.
PAYLOAD_TOP_LEVEL_KEYS = frozenset(
    {
        "offset",
        "limit",
        "include_fields",
        "exclude_fields",
        "sort_field",
        "sort_order",
        "search_id",
    }
)

NIHREPORTER_DIALECT = QueryDialect(
    page_size_param="limit",
    max_page_size=NIHREPORTER_MAX_PAGE_SIZE,
    default_page_size=NIHREPORTER_PAGE_SIZE,
    iterate_page_size=NIHREPORTER_ITERATE_PAGE_SIZE,
    count_page_size=1,
    page_param=None,
    offset_param="offset",
    max_offset=PUBLICATIONS_MAX_OFFSET,
    cursor_param=None,
    sort_param="sort_field",
    query_param=None,
    select_param=None,
)


#: The shared dialect with the deeper offset cap of the projects route.
PROJECTS_DIALECT = replace(NIHREPORTER_DIALECT, max_offset=PROJECTS_MAX_OFFSET)


__all__ = [
    "NIHREPORTER_API_BASE_URL",
    "NIHREPORTER_DIALECT",
    "NIHREPORTER_ITERATE_PAGE_SIZE",
    "NIHREPORTER_MAX_PAGE_SIZE",
    "NIHREPORTER_PAGE_SIZE",
    "PAYLOAD_TOP_LEVEL_KEYS",
    "PUBLICATIONS_MAX_OFFSET",
    "PROJECTS_DIALECT",
    "PROJECTS_MAX_OFFSET",
]
