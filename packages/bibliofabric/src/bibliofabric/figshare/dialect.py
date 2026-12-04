"""Figshare query dialect constants.

``FIGSHARE_DIALECT`` tells bibliofabric how Figshare names its query
parameters. The resource-client base that consumes these constants lives in
:mod:`bibliofabric.figshare._async.resources` (its sync twin is generated
from it).
"""

from bibliofabric.paging import QueryDialect

#: Base URL of the Figshare REST API. The trailing slash matters: httpx
#: joins relative paths onto it (``v2/`` + ``articles`` keeps the segment).
FIGSHARE_API_BASE_URL = "https://api.figshare.com/v2/"

#: Largest ``page_size`` the API accepts; larger values answer HTTP 400.
FIGSHARE_MAX_PAGE_SIZE = 1000

#: ``page_size`` the API answers without the parameter.
FIGSHARE_DEFAULT_PAGE_SIZE = 10

#: Largest ``offset`` the API accepts (verified live); larger values answer
#: HTTP 400. It also caps the start offset ``(page - 1) * page_size``: the
#: API has no route that reports totals, and deeper walks continue through
#: the ``X-Cursor`` header of :data:`FIGSHARE_DIALECT`.
FIGSHARE_MAX_OFFSET = 5000

#: ``order`` fields of the articles routes (list and search).
ARTICLE_ORDER_FIELDS = frozenset(
    {
        "created_date",
        "published_date",
        "modified_date",
        "views",
        "shares",
        "downloads",
        "cites",
    }
)

#: ``order`` fields of the collections routes.
COLLECTION_ORDER_FIELDS = frozenset(
    {
        "created_date",
        "published_date",
        "modified_date",
        "views",
        "shares",
        "cites",
    }
)

#: ``order`` fields of the projects routes.
PROJECT_ORDER_FIELDS = frozenset({"published_date", "modified_date", "views"})

#: ``item_type`` ids of the article routes, keyed by the name the item types
#: route reports (``dataset`` is 3, so the datasets of Figshare are the
#: articles with ``item_type=3``; there is no ``/datasets`` route).
ITEM_TYPE_IDS: dict[str, int] = {
    "figure": 1,
    "media": 2,
    "dataset": 3,
    "poster": 5,
    "journal_contribution": 6,
    "presentation": 7,
    "thesis": 8,
    "software": 9,
    "online_resource": 11,
    "preprint": 12,
    "book": 13,
    "conference_contribution": 14,
    "chapter": 15,
    "peer_review": 16,
    "educational_resource": 17,
    "report": 18,
    "standard": 19,
    "composition": 20,
    "funding": 21,
    "physical_object": 22,
    "data_management_plan": 23,
    "workflow": 24,
    "monograph": 25,
    "performance": 26,
    "event": 27,
    "service": 28,
    "model": 29,
}

FIGSHARE_DIALECT = QueryDialect(
    page_size_param="page_size",
    max_page_size=FIGSHARE_MAX_PAGE_SIZE,
    default_page_size=FIGSHARE_DEFAULT_PAGE_SIZE,
    iterate_page_size=FIGSHARE_MAX_PAGE_SIZE,
    count_page_size=0,
    page_param="page",
    page_start=1,
    max_offset=FIGSHARE_MAX_OFFSET,
    sort_param="order",
    query_param="search_for",
    select_param=None,
    cursor_header="X-Cursor",
    next_cursor_header="X-Cursor",
)

#: Dialect of the unpaged vocabulary routes (``/categories``, ``/licenses``,
#: ``/item_types``, ``/altmetric/institutions``): they answer every entry in
#: one body and accept no paging, sorting, or query parameters.
FIGSHARE_UNPAGED_DIALECT = QueryDialect(
    page_size_param=None,
    max_page_size=FIGSHARE_MAX_PAGE_SIZE,
    default_page_size=FIGSHARE_MAX_PAGE_SIZE,
    iterate_page_size=None,
    count_page_size=0,
    page_param=None,
    query_param=None,
    sort_param=None,
    select_param=None,
)

__all__ = [
    "ARTICLE_ORDER_FIELDS",
    "COLLECTION_ORDER_FIELDS",
    "FIGSHARE_API_BASE_URL",
    "FIGSHARE_DEFAULT_PAGE_SIZE",
    "FIGSHARE_DIALECT",
    "FIGSHARE_MAX_OFFSET",
    "FIGSHARE_MAX_PAGE_SIZE",
    "FIGSHARE_UNPAGED_DIALECT",
    "ITEM_TYPE_IDS",
    "PROJECT_ORDER_FIELDS",
]
