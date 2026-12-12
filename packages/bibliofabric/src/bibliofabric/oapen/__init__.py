"""bibliofabric.oapen: Python interface for the OAPEN Library REST API and OAI-PMH."""

from . import export as _export  # registers as_record adapters
from ._async.client import OapenClient
from ._async.resources import WorksResource
from ._sync.client import OapenSyncClient
from ._sync.resources import WorksSyncResource
from .config import OapenSettings
from .dialect import (
    OAPEN_DIALECT,
    OAPEN_MAX_PAGE_SIZE,
    OAPEN_OAI_BASE_URL,
    OAPEN_OAI_PATH,
    OAPEN_REST_BASE_URL,
    OAPEN_SORT_FIELDS,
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
from .models import OapenWork

__all__ = [
    "OAPEN_DIALECT",
    "OAPEN_MAX_PAGE_SIZE",
    "OAPEN_OAI_BASE_URL",
    "OAPEN_OAI_PATH",
    "OAPEN_REST_BASE_URL",
    "OAPEN_SORT_FIELDS",
    "OapenClient",
    "OapenSettings",
    "OapenSyncClient",
    "OapenWork",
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
