"""bibliofabric.zenodo: Python interface for the Zenodo REST API."""

from ._async.client import ZenodoClient
from ._async.communities import CommunitiesResource
from ._async.oai import OaiResource
from ._async.records import RecordsResource
from ._async.vocabularies import VocabulariesResource
from ._sync.client import ZenodoSyncClient
from ._sync.communities import CommunitiesSyncResource
from ._sync.oai import OaiSyncResource
from ._sync.records import RecordsSyncResource
from ._sync.vocabularies import VocabulariesSyncResource
from .config import ZenodoSettings
from .dialect import (
    RECORD_EXPORT_FORMATS,
    RECORD_SORT_OPTIONS,
    TOP_LEVEL_VOCABULARIES,
    ZENODO_API_BASE_URL,
    ZENODO_DEFAULT_PAGE_SIZE,
    ZENODO_MAX_PAGE_SIZE,
    ZENODO_MAX_RESULT_WINDOW,
    ZENODO_OAI_BASE_URL,
)
from .filters import all_of, any_of, community, phrase, resource_type, term
from .ids import normalize_community_slug, normalize_record_id
from .models import (
    OaiFormats,
    OaiIdentifiers,
    OaiIdentifyResponse,
    OaiRecordResponse,
    OaiRecords,
    OaiSets,
    ZenodoCommunity,
    ZenodoFiles,
    ZenodoRecord,
    ZenodoVocabulary,
)

__all__ = [
    "CommunitiesResource",
    "CommunitiesSyncResource",
    "OaiFormats",
    "OaiIdentifiers",
    "OaiIdentifyResponse",
    "OaiRecordResponse",
    "OaiRecords",
    "OaiResource",
    "OaiSets",
    "OaiSyncResource",
    "RECORD_EXPORT_FORMATS",
    "RECORD_SORT_OPTIONS",
    "RecordsResource",
    "RecordsSyncResource",
    "TOP_LEVEL_VOCABULARIES",
    "VocabulariesResource",
    "VocabulariesSyncResource",
    "ZenodoClient",
    "ZenodoCommunity",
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
    "all_of",
    "any_of",
    "community",
    "normalize_community_slug",
    "normalize_record_id",
    "phrase",
    "resource_type",
    "term",
]
