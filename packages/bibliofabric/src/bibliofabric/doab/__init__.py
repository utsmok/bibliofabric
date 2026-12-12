"""bibliofabric.doab: Python interface for the DOAB REST API and OAI-PMH."""

from . import export as _export  # registers as_record adapters
from ._async.client import DoabClient
from ._async.resources import WorksResource
from ._sync.client import DoabSyncClient
from ._sync.resources import WorksSyncResource
from .config import DoabSettings
from .dialect import (
    DOAB_DIALECT,
    DOAB_MAX_PAGE_SIZE,
    DOAB_OAI_BASE_URL,
    DOAB_OAI_PATH,
    DOAB_REST_BASE_URL,
    DOAB_SORT_FIELDS,
)
from .filters import (
    added_between,
    all_of,
    any_of,
    collection,
    funded_by,
    phrase,
    published_by,
    term,
    title,
)
from .ids import normalize_handle
from .models import DoabWork

__all__ = [
    "DOAB_DIALECT",
    "DOAB_MAX_PAGE_SIZE",
    "DOAB_OAI_BASE_URL",
    "DOAB_OAI_PATH",
    "DOAB_REST_BASE_URL",
    "DOAB_SORT_FIELDS",
    "DoabClient",
    "DoabSettings",
    "DoabSyncClient",
    "DoabWork",
    "WorksResource",
    "WorksSyncResource",
    "added_between",
    "all_of",
    "any_of",
    "collection",
    "funded_by",
    "normalize_handle",
    "phrase",
    "published_by",
    "term",
    "title",
]
