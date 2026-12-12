"""bibliofabric.dryad: Python interface for the Dryad API v2."""

from . import export as _export  # registers as_record adapters
from ._async.client import DryadClient
from ._async.datasets import DatasetsResource
from ._async.files import FilesResource
from ._async.reports import ReportsResource
from ._async.versions import VersionsResource
from ._sync.client import DryadSyncClient
from ._sync.datasets import DatasetsSyncResource
from ._sync.files import FilesSyncResource
from ._sync.reports import ReportsSyncResource
from ._sync.versions import VersionsSyncResource
from .config import DryadSettings
from .dialect import (
    DRYAD_API_BASE_URL,
    DRYAD_DEFAULT_PAGE_SIZE,
    DRYAD_MAX_PAGE_SIZE,
    DRYAD_OAUTH_TOKEN_URL,
)
from .filters import DryadBrowseFilters, DryadSearchFilters
from .ids import normalize_dryad_doi
from .models import (
    DryadAffiliation,
    DryadAuthor,
    DryadDataset,
    DryadFile,
    DryadFunder,
    DryadLocation,
    DryadMetrics,
    DryadRelatedWork,
    DryadRole,
    DryadVersion,
    DryadVersionFields,
)

__all__ = [
    "DRYAD_API_BASE_URL",
    "DRYAD_DEFAULT_PAGE_SIZE",
    "DRYAD_MAX_PAGE_SIZE",
    "DRYAD_OAUTH_TOKEN_URL",
    "DryadAffiliation",
    "DryadAuthor",
    "DryadBrowseFilters",
    "DryadClient",
    "DryadDataset",
    "DryadFile",
    "DryadFunder",
    "DryadLocation",
    "DryadMetrics",
    "DryadRelatedWork",
    "DryadRole",
    "DryadSearchFilters",
    "DryadSettings",
    "DryadSyncClient",
    "DryadVersion",
    "DryadVersionFields",
    "DatasetsResource",
    "DatasetsSyncResource",
    "FilesResource",
    "FilesSyncResource",
    "ReportsResource",
    "ReportsSyncResource",
    "VersionsResource",
    "VersionsSyncResource",
    "normalize_dryad_doi",
]
