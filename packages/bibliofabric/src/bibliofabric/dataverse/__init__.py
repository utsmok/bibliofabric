"""bibliofabric.dataverse: Python interface for the Dataverse APIs."""

from . import export as _export  # registers as_record adapters
from ._async.access import AccessResource
from ._async.client import DataverseClient
from ._async.datasets import DatasetsResource
from ._async.dataverses import DataversesResource
from ._async.files import FilesResource
from ._async.info import InfoResource
from ._async.metrics import MetricsResource
from ._async.search import SearchResource
from ._sync.access import AccessSyncResource
from ._sync.client import DataverseSyncClient
from ._sync.datasets import DatasetsSyncResource
from ._sync.dataverses import DataversesSyncResource
from ._sync.files import FilesSyncResource
from ._sync.info import InfoSyncResource
from ._sync.metrics import MetricsSyncResource
from ._sync.search import SearchSyncResource
from .config import DataverseSettings
from .dialect import (
    DATAVERSE_BASE_URL,
    DATAVERSE_DEFAULT_PAGE_SIZE,
    DATAVERSE_DIALECT,
    DATAVERSE_KEY_HEADER,
    DATAVERSE_LIMIT_OFFSET_DIALECT,
    DATAVERSE_MAX_PAGE_SIZE,
    FILE_ACCESS_STATUSES,
    FILE_ORDER_CRITERIA,
    SEARCH_ORDERS,
    SEARCH_SORT_FIELDS,
    SEARCH_TYPES,
    VERSION_SPECIFIERS,
    parse_search_sort,
    validate_exporter,
    validate_metric_name,
    validate_month,
)
from .ids import (
    is_persistent_id,
    normalize_dataset_id,
    normalize_dataset_version,
    normalize_dataverse_alias,
    normalize_file_id,
    normalize_persistent_id,
)
from .models import (
    DataFile,
    Dataset,
    DatasetVersion,
    Dataverse,
    DataverseContact,
    DataverseContent,
    ExportFormatInfo,
    ExportFormats,
    Facet,
    FileChecksum,
    FileMetadata,
    License,
    MetadataBlock,
    MetadataBlockDefinition,
    MetadataBlocks,
    MetadataBlockSummary,
    MetadataFieldType,
    MetadataFieldValue,
    MetricResponse,
    SearchContact,
    SearchResult,
    ServerInfo,
    ServerVersion,
)

__all__ = [
    "AccessResource",
    "AccessSyncResource",
    "DATAVERSE_BASE_URL",
    "DATAVERSE_DEFAULT_PAGE_SIZE",
    "DATAVERSE_DIALECT",
    "DATAVERSE_KEY_HEADER",
    "DATAVERSE_LIMIT_OFFSET_DIALECT",
    "DATAVERSE_MAX_PAGE_SIZE",
    "DataFile",
    "Dataverse",
    "DataverseClient",
    "DataverseContact",
    "DataverseContent",
    "DataversesResource",
    "DataversesSyncResource",
    "Dataset",
    "DatasetsResource",
    "DatasetsSyncResource",
    "DatasetVersion",
    "DataverseSettings",
    "DataverseSyncClient",
    "ExportFormatInfo",
    "ExportFormats",
    "Facet",
    "FILE_ACCESS_STATUSES",
    "FILE_ORDER_CRITERIA",
    "FileChecksum",
    "FileMetadata",
    "FilesResource",
    "FilesSyncResource",
    "InfoResource",
    "InfoSyncResource",
    "License",
    "MetadataBlock",
    "MetadataBlockDefinition",
    "MetadataBlocks",
    "MetadataBlockSummary",
    "MetadataFieldValue",
    "MetadataFieldType",
    "MetricResponse",
    "MetricsResource",
    "MetricsSyncResource",
    "SEARCH_ORDERS",
    "SEARCH_SORT_FIELDS",
    "SEARCH_TYPES",
    "SearchContact",
    "SearchResource",
    "SearchResult",
    "SearchSyncResource",
    "ServerInfo",
    "ServerVersion",
    "VERSION_SPECIFIERS",
    "is_persistent_id",
    "normalize_dataverse_alias",
    "normalize_dataset_id",
    "normalize_dataset_version",
    "normalize_file_id",
    "normalize_persistent_id",
    "parse_search_sort",
    "validate_exporter",
    "validate_metric_name",
    "validate_month",
]
