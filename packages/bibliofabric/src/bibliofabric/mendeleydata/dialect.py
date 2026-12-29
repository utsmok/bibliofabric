"""Constants of the Mendeley Data public API.

Mendeley Data serves two anonymous read surfaces on ``data.mendeley.com``:
the JSON API under ``/public-api`` (one dataset, its versions, files,
folders, snapshot and metrics, and the tenant of a dataset) and the
OAI-PMH repository under ``/oai`` (every published dataset record). The
documented API on ``https://api.data.mendeley.com`` adds a dataset list and
a search route, and it answers 401 without a bearer token.
"""

from bibliofabric.paging import QueryDialect

#: Base URL of the anonymous JSON API.
MENDELEY_DATA_API_BASE_URL = "https://data.mendeley.com/public-api"

#: Base URL of the OAI-PMH repository, the public list route.
MENDELEY_DATA_OAI_BASE_URL = "https://data.mendeley.com/oai"

#: ``folder_id`` value that addresses the files outside every folder.
ROOT_FOLDER_ID = "root"

#: Path segments of the file URL route; each answers a URL to the same S3 object.
FILE_EVENTS = frozenset({"file_downloaded", "file_viewed"})

MENDELEY_DATA_DIALECT = QueryDialect(
    page_size_param=None,
    page_param=None,
    sort_param=None,
    query_param=None,
    select_param=None,
)

__all__ = [
    "FILE_EVENTS",
    "MENDELEY_DATA_API_BASE_URL",
    "MENDELEY_DATA_DIALECT",
    "MENDELEY_DATA_OAI_BASE_URL",
    "ROOT_FOLDER_ID",
]
