"""Query dialect and route constants for the NSF Award Search client.

The v1 award search pages by ``offset`` and ``rpp`` with two live limits:
``rpp`` is clamped to 3,000 by the server, and a request fails unless
``offset + rpp`` stays at or under 10,000. The docs page still claims a
25-record page cap; the live API accepts far larger pages.
"""

from bibliofabric.paging import QueryDialect

#: Base URL shared by the v1 award routes and the v2 lookup routes.
NSFAWARDS_API_BASE_URL = "https://api.nsf.gov/services"

#: Highest ``rpp`` the server honors; larger values are clamped silently.
NSFAWARDS_MAX_PAGE_SIZE = 3_000

#: ``offset + rpp`` must stay at or under this value or the request fails.
NSFAWARDS_MAX_WINDOW = 10_000

#: Page size ``iterate()`` uses; 2,500 divides the 10,000-record window
#: into whole pages, so iteration ends on a clean boundary.
NSFAWARDS_ITERATE_PAGE_SIZE = 2_500

#: Highest ``offset`` accepted by the framework guard before the combined
#: ``offset + rpp`` check runs.
NSFAWARDS_MAX_OFFSET = NSFAWARDS_MAX_WINDOW - 1

NSFAWARDS_DIALECT = QueryDialect(
    page_size_param="rpp",
    max_page_size=NSFAWARDS_MAX_PAGE_SIZE,
    default_page_size=25,
    iterate_page_size=NSFAWARDS_ITERATE_PAGE_SIZE,
    count_page_size=1,
    page_param=None,
    offset_param="offset",
    max_offset=NSFAWARDS_MAX_OFFSET,
    window_cap=NSFAWARDS_MAX_WINDOW,
    cursor_param=None,
    sort_param="sortKey",
    query_param="keyword",
    select_param=None,
)

#: Fields the ``sortKey`` parameter accepts. The API controls the sort
#: direction itself, so ``startDate`` sorts descending and the rest ascending.
SORT_FIELDS = frozenset(
    {
        "awardNumber",
        "awardTitle",
        "nsfOrganization",
        "startDate",
        "principalInvestigator",
        "organization",
        "state",
        "programOfficer",
    }
)

__all__ = [
    "NSFAWARDS_API_BASE_URL",
    "NSFAWARDS_DIALECT",
    "NSFAWARDS_ITERATE_PAGE_SIZE",
    "NSFAWARDS_MAX_OFFSET",
    "NSFAWARDS_MAX_PAGE_SIZE",
    "NSFAWARDS_MAX_WINDOW",
    "SORT_FIELDS",
]
