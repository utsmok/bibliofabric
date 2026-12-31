"""CORE query dialect constants.

``CORE_DIALECT`` tells bibliofabric how CORE names its search query
parameters. The resource base that consumes the dialect lives in
``_async/dialect.py``.
"""

from bibliofabric.paging import QueryDialect

#: Entity types of the shared search route ``/search/{entityType}``.
ENTITY_TYPES = ("works", "outputs", "data-providers", "journals")

#: ``accept`` values of ``GET /works/{id}/download``.
WORKS_DOWNLOAD_ACCEPT = ("application/pdf", "application/msword")

#: ``format`` values of ``GET /works/{id}/download``.
WORKS_DOWNLOAD_FORMATS = ("tei", "pdf", "txt", "raw")

#: CORE pages search results by ``offset`` + ``limit`` and documents a
#: 10,000-result ceiling for the simple search; deeper walks need the
#: harvest notebooks, not the search route.
CORE_MAX_OFFSET = 10_000

CORE_DIALECT = QueryDialect(
    page_size_param="limit",
    max_page_size=100,
    default_page_size=10,
    iterate_page_size=100,
    page_param=None,
    offset_param="offset",
    max_offset=CORE_MAX_OFFSET,
    cursor_param=None,
    sort_param=None,
    query_param="q",
    select_param=None,
)

__all__ = [
    "CORE_DIALECT",
    "CORE_MAX_OFFSET",
    "ENTITY_TYPES",
    "WORKS_DOWNLOAD_ACCEPT",
    "WORKS_DOWNLOAD_FORMATS",
]
