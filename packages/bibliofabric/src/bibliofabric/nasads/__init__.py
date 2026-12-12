"""bibliofabric.nasads: Python interface for the NASA ADS Developer API."""

from . import export as _export  # registers as_record adapters
from ._async.client import NasAdsClient
from ._async.exports import (
    EXPORT_FORMATS,
    CslJournalFormat,
    CslOutputFormat,
    CslStyle,
    ExportFormat,
    ExportsResource,
)
from ._async.libraries import (
    LibrariesResource,
    LibraryAccessType,
    LibraryOrder,
    LibrarySort,
)
from ._async.metrics import MetricsHistogram, MetricsResource, MetricsType
from ._async.records import RecordsResource
from ._async.tokens import TokensResource
from ._async.vault import VaultResource
from ._sync.client import NasAdsSyncClient
from ._sync.exports import ExportsSyncResource
from ._sync.libraries import LibrariesSyncResource
from ._sync.metrics import MetricsSyncResource
from ._sync.records import RecordsSyncResource
from ._sync.tokens import TokensSyncResource
from ._sync.vault import VaultSyncResource
from .config import NasAdsSettings
from .dialect import (
    DEFAULT_SELECT_FIELDS,
    MAX_BIBCODES_PER_REQUEST,
    NASADS_API_BASE_URL,
    NASADS_DIALECT,
    NASADS_MAX_PAGE_SIZE,
)
from .filters import RecordFilters
from .models import (
    Doc,
    ExportResult,
    Library,
    LibraryContents,
    LibraryList,
    LibraryUpdates,
    MetricsCitationStats,
    MetricsHistograms,
    MetricsIndicators,
    MetricsResponse,
    MetricsStats,
    StoredQuery,
    Token,
    TokenAnalysis,
)
from .unwrapper import NasAdsUnwrapper

__all__ = [
    "DEFAULT_SELECT_FIELDS",
    "Doc",
    "EXPORT_FORMATS",
    "ExportFormat",
    "ExportResult",
    "ExportsResource",
    "ExportsSyncResource",
    "CslJournalFormat",
    "CslOutputFormat",
    "CslStyle",
    "Library",
    "LibraryAccessType",
    "LibraryContents",
    "LibraryList",
    "LibraryOrder",
    "LibrarySort",
    "LibraryUpdates",
    "LibrariesResource",
    "LibrariesSyncResource",
    "MAX_BIBCODES_PER_REQUEST",
    "MetricsCitationStats",
    "MetricsHistogram",
    "MetricsHistograms",
    "MetricsIndicators",
    "MetricsResponse",
    "MetricsResource",
    "MetricsStats",
    "MetricsSyncResource",
    "MetricsType",
    "NASADS_API_BASE_URL",
    "NASADS_DIALECT",
    "NASADS_MAX_PAGE_SIZE",
    "NasAdsClient",
    "NasAdsSettings",
    "NasAdsSyncClient",
    "NasAdsUnwrapper",
    "RecordFilters",
    "RecordsResource",
    "RecordsSyncResource",
    "StoredQuery",
    "Token",
    "TokenAnalysis",
    "TokensResource",
    "TokensSyncResource",
    "VaultResource",
    "VaultSyncResource",
]
