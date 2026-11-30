"""bibliofabric.nasads: Python interface for the NASA ADS Developer API."""

from ._async.client import NasAdsClient
from ._async.exports import (
    EXPORT_FORMATS,
    CslJournalFormat,
    CslOutputFormat,
    CslStyle,
    ExportFormat,
    ExportsResource,
)
from ._async.records import RecordsResource
from ._async.tokens import TokensResource
from ._sync.client import NasAdsSyncClient
from ._sync.exports import ExportsSyncResource
from ._sync.records import RecordsSyncResource
from ._sync.tokens import TokensSyncResource
from .config import NasAdsSettings
from .dialect import (
    DEFAULT_SELECT_FIELDS,
    MAX_BIBCODES_PER_REQUEST,
    NASADS_API_BASE_URL,
    NASADS_DIALECT,
    NASADS_MAX_PAGE_SIZE,
)
from .filters import RecordFilters
from .models import Doc, ExportResult, Token, TokenAnalysis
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
    "MAX_BIBCODES_PER_REQUEST",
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
    "Token",
    "TokenAnalysis",
    "TokensResource",
    "TokensSyncResource",
]
