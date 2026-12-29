"""bibliofabric.sciencedatabank: Python interface for Science Data Bank
(scidb.cn): DOI resolution, file tree listings, and verified downloads."""

from ._async.client import ScienceDataBankClient
from ._async.resources.datasets import DatasetsResource
from ._sync.client import ScienceDataBankSyncClient
from ._sync.resources.datasets import DatasetsSyncResource
from .config import ScienceDataBankSettings
from .dialect import (
    DATACITE_DOI_URL,
    DEFAULT_BASE_URL,
    DEFAULT_DOWNLOAD_BASE_URL,
    DOI_PREFIXES,
    LISTING_PATH,
    PAGE_SIZE,
    SUCCESS_CODE,
)
from .ids import is_sciencedatabank_doi, listing_version, parse_dataset_reference
from .models import DatasetHeader, DatasetTitle, FileEntry, ListingEnvelope

__all__ = [
    "DATACITE_DOI_URL",
    "DatasetHeader",
    "DatasetTitle",
    "DatasetsResource",
    "DatasetsSyncResource",
    "DEFAULT_BASE_URL",
    "DEFAULT_DOWNLOAD_BASE_URL",
    "DOI_PREFIXES",
    "FileEntry",
    "is_sciencedatabank_doi",
    "LISTING_PATH",
    "listing_version",
    "ListingEnvelope",
    "PAGE_SIZE",
    "parse_dataset_reference",
    "ScienceDataBankClient",
    "ScienceDataBankSettings",
    "ScienceDataBankSyncClient",
    "SUCCESS_CODE",
]
