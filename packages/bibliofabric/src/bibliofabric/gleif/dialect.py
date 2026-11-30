"""GLEIF query dialect constants.

``GLEIF_DIALECT`` tells bibliofabric how the GLEIF API names its query
parameters. The resource base that consumes it lives in
:mod:`bibliofabric.gleif._async.resources`.
"""

from bibliofabric.paging import QueryDialect

#: Base URL of the GLEIF API.
GLEIF_API_BASE_URL = "https://api.gleif.org/api/v1"

#: Base URL of the LEI record export service, which lives outside ``/api/v1``.
GLEIF_EXPORT_BASE_URL = "https://api.gleif.org/export/v1"

#: The page size the API answers with when ``page[size]`` is absent.
GLEIF_PAGE_SIZE = 15

#: Maximum ``page[size]``; larger values are a 400 answer.
GLEIF_MAX_PAGE_SIZE = 200

#: Page size ``iterate()`` uses; numbered paging has no depth limit, so the
#: client walks as few pages as possible.
GLEIF_ITERATE_PAGE_SIZE = 200

#: File formats the export service produces.
GLEIF_EXPORT_FORMATS = frozenset({"csv", "xlsx", "json"})

#: ``field`` values of the completion routes.
GLEIF_SEARCH_FIELDS = frozenset({"fulltext", "entity.legalName", "owns", "ownedBy"})


GLEIF_DIALECT = QueryDialect(
    page_size_param="page[size]",
    max_page_size=GLEIF_MAX_PAGE_SIZE,
    default_page_size=GLEIF_PAGE_SIZE,
    iterate_page_size=GLEIF_ITERATE_PAGE_SIZE,
    count_page_size=1,
    page_param="page[number]",
    page_start=1,
    cursor_param=None,
    sort_param="sort",
    query_param=None,
    select_param=None,
)

#: Dialect of the completion routes: no paging parameters, the search term
#: travels in ``q``.
GLEIF_COMPLETIONS_DIALECT = QueryDialect(
    page_size_param=None,
    page_param=None,
    cursor_param=None,
    sort_param=None,
    query_param="q",
    select_param=None,
)

__all__ = [
    "GLEIF_API_BASE_URL",
    "GLEIF_COMPLETIONS_DIALECT",
    "GLEIF_DIALECT",
    "GLEIF_EXPORT_BASE_URL",
    "GLEIF_EXPORT_FORMATS",
    "GLEIF_ITERATE_PAGE_SIZE",
    "GLEIF_MAX_PAGE_SIZE",
    "GLEIF_PAGE_SIZE",
    "GLEIF_SEARCH_FIELDS",
]
