"""Constants of the Internet Archive Scholar API (fatcat v2).

Internet Archive Scholar serves the fatcat catalog under
``/api/fatcat/v2`` on ``scholar.archive.org``. Every entity has a lookup
route (``?id_type=...&id_value=...``) and a get route; the lists that hang
off an entity page with ``limit`` and ``offset`` and answer
``{"items": [...], "count": <total>}``. The document
``https://scholar.archive.org/api/fatcat/v2/openapi.json`` (read
2026-12-29, OpenAPI 3.1.0, 47 paths) lists the routes and the parameter
enums; it carries no server entry.
"""

from bibliofabric.paging import QueryDialect

#: Host of Internet Archive Scholar.
INTERNET_ARCHIVE_SCHOLAR_BASE_URL = "https://scholar.archive.org"

#: Path prefix of every route.
API_PATH = "api/fatcat/v2"

#: Host of the Wayback Machine, where a capture is downloaded from.
WEB_ARCHIVE_HOST = "web.archive.org"

#: ``id_type`` values of the release lookup routes.
RELEASE_ID_TYPES = frozenset(
    {
        "doi",
        "pmid",
        "pmcid",
        "wikidata_qid",
        "core_id",
        "ark",
        "arxiv",
        "dblp",
        "doaj",
        "hdl",
        "isbn13",
        "jstor",
        "mag",
        "legacy_ident",
    }
)

#: ``id_type`` values of the container lookup route.
CONTAINER_ID_TYPES = frozenset(
    {"issnl", "issne", "issnp", "wikidata_qid", "legacy_ident"}
)

#: ``id_type`` values of the file lookup route.
FILE_ID_TYPES = frozenset({"sha1", "sha256", "md5", "legacy_ident"})

#: ``id_type`` values of the creator lookup route.
CREATOR_ID_TYPES = frozenset({"orcid", "legacy_ident"})

#: The work lookup route accepts this one ``id_type`` only.
WORK_ID_TYPES = frozenset({"legacy_ident"})

#: Statuses the full-text lookup answers with a ``Location`` header.
REDIRECT_STATUSES = frozenset({301, 302, 303, 307, 308})

#: Documented default of ``limit`` on every list route (minimum 1).
LIST_PAGE_SIZE = 100

INTERNET_ARCHIVE_SCHOLAR_DIALECT = QueryDialect(
    page_size_param=None,
    page_param=None,
    sort_param=None,
    query_param=None,
    select_param=None,
)

#: The entity lists: ``limit`` and ``offset``, one-based pages in the client.
INTERNET_ARCHIVE_SCHOLAR_LIST_DIALECT = QueryDialect(
    page_size_param="limit",
    max_page_size=LIST_PAGE_SIZE,
    default_page_size=LIST_PAGE_SIZE,
    page_param=None,
    page_start=1,
    offset_param="offset",
    sort_param=None,
    query_param=None,
    select_param=None,
)

__all__ = [
    "API_PATH",
    "CONTAINER_ID_TYPES",
    "CREATOR_ID_TYPES",
    "FILE_ID_TYPES",
    "INTERNET_ARCHIVE_SCHOLAR_BASE_URL",
    "INTERNET_ARCHIVE_SCHOLAR_DIALECT",
    "INTERNET_ARCHIVE_SCHOLAR_LIST_DIALECT",
    "LIST_PAGE_SIZE",
    "REDIRECT_STATUSES",
    "RELEASE_ID_TYPES",
    "WEB_ARCHIVE_HOST",
    "WORK_ID_TYPES",
]
