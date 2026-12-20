"""bibliofabric.zenodo: Python interface for the Zenodo REST API."""

from . import export as _export  # registers as_record adapters
from ._async.client import ZenodoClient
from ._async.communities import CommunitiesResource
from ._async.depositions import DepositionsResource
from ._async.records import RecordsResource
from ._async.vocabularies import VocabulariesResource
from ._sync.client import ZenodoSyncClient
from ._sync.communities import CommunitiesSyncResource
from ._sync.depositions import DepositionsSyncResource
from ._sync.records import RecordsSyncResource
from ._sync.vocabularies import VocabulariesSyncResource
from .config import DEFAULT_OAUTH_SCOPE, ZenodoSettings
from .dialect import (
    RECORD_EXPORT_FORMATS,
    RECORD_SORT_OPTIONS,
    TOP_LEVEL_VOCABULARIES,
    ZENODO_API_BASE_URL,
    ZENODO_DEFAULT_PAGE_SIZE,
    ZENODO_MAX_PAGE_SIZE,
    ZENODO_MAX_RESULT_WINDOW,
    ZENODO_OAI_BASE_URL,
    ZENODO_OAI_ERROR_STATUS,
    ZENODO_OAI_PATH,
    ZENODO_OAUTH_TOKEN_PATH,
)
from .filters import all_of, any_of, community, phrase, resource_type, term
from .ids import normalize_community_slug, normalize_record_id
from .models import (
    ZenodoCommunity,
    ZenodoDeposition,
    ZenodoDepositionFile,
    ZenodoFiles,
    ZenodoRecord,
    ZenodoVocabulary,
)

__all__ = [
    "CommunitiesResource",
    "CommunitiesSyncResource",
    "DEFAULT_OAUTH_SCOPE",
    "DepositionsResource",
    "DepositionsSyncResource",
    "RECORD_EXPORT_FORMATS",
    "RECORD_SORT_OPTIONS",
    "RecordsResource",
    "RecordsSyncResource",
    "TOP_LEVEL_VOCABULARIES",
    "VocabulariesResource",
    "VocabulariesSyncResource",
    "ZenodoClient",
    "ZenodoCommunity",
    "ZenodoDeposition",
    "ZenodoDepositionFile",
    "ZenodoFiles",
    "ZenodoRecord",
    "ZenodoSettings",
    "ZenodoSyncClient",
    "ZenodoVocabulary",
    "ZENODO_API_BASE_URL",
    "ZENODO_DEFAULT_PAGE_SIZE",
    "ZENODO_MAX_PAGE_SIZE",
    "ZENODO_MAX_RESULT_WINDOW",
    "ZENODO_OAI_BASE_URL",
    "ZENODO_OAI_ERROR_STATUS",
    "ZENODO_OAI_PATH",
    "ZENODO_OAUTH_TOKEN_PATH",
    "all_of",
    "any_of",
    "community",
    "normalize_community_slug",
    "normalize_record_id",
    "phrase",
    "resource_type",
    "term",
]
