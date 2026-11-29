"""bibliofabric.crossref: Python interface for the Crossref REST API."""

from bibliofabric import Page
from bibliofabric.exceptions import (
    APIError,
    AuthError,
    BibliofabricError,
    ConfigurationError,
    NetworkError,
    NotFoundError,
    RateLimitError,
    TimeoutError,
    ValidationError,
)

from ._async.client import CrossrefClient
from ._async.datacitations import DataCitationsResource
from ._async.dialect import CrossrefResourceClient
from ._async.funders import FundersResource, FunderWorksResource
from ._async.journals import JournalsResource
from ._async.licenses import LicensesResource
from ._async.members import MembersResource
from ._async.prefixes import PrefixesResource
from ._async.types import TypesResource
from ._async.works import ScopedWorksResource, WorksResource
from ._sync.client import CrossrefSyncClient
from ._sync.datacitations import SyncDataCitationsResource
from ._sync.dialect import CrossrefResourceSyncClient
from ._sync.funders import SyncFundersResource, SyncFunderWorksResource
from ._sync.journals import SyncJournalsResource
from ._sync.licenses import SyncLicensesResource
from ._sync.members import SyncMembersResource
from ._sync.prefixes import SyncPrefixesResource
from ._sync.types import SyncTypesResource
from ._sync.works import SyncScopedWorksResource, SyncWorksResource
from .config import CrossrefSettings, get_settings
from .filters import FunderFilters, MemberFilters, WorksFilters
from .models import (
    Agency,
    Contributor,
    CrossRefDate,
    CrossRefType,
    DataCitation,
    DataCitationEnd,
    Funder,
    FunderRef,
    IssnType,
    Journal,
    License,
    LicenseRef,
    Member,
    Prefix,
    UpdateTo,
    Work,
    WorkAgency,
)

__all__ = [
    "Agency",
    "APIError",
    "AuthError",
    "BibliofabricError",
    "ConfigurationError",
    "Contributor",
    "CrossRefDate",
    "CrossRefType",
    "CrossrefResourceClient",
    "CrossrefResourceSyncClient",
    "DataCitation",
    "DataCitationEnd",
    "DataCitationsResource",
    "Funder",
    "FunderFilters",
    "FunderRef",
    "FunderWorksResource",
    "FundersResource",
    "get_settings",
    "IssnType",
    "Journal",
    "JournalsResource",
    "License",
    "LicenseRef",
    "LicensesResource",
    "Member",
    "MemberFilters",
    "MembersResource",
    "NetworkError",
    "NotFoundError",
    "Page",
    "Prefix",
    "PrefixesResource",
    "RateLimitError",
    "ScopedWorksResource",
    "CrossrefClient",
    "CrossrefSettings",
    "CrossrefSyncClient",
    "SyncDataCitationsResource",
    "SyncFunderWorksResource",
    "SyncFundersResource",
    "SyncJournalsResource",
    "SyncLicensesResource",
    "SyncMembersResource",
    "SyncPrefixesResource",
    "SyncScopedWorksResource",
    "SyncTypesResource",
    "SyncWorksResource",
    "TimeoutError",
    "TypesResource",
    "UpdateTo",
    "ValidationError",
    "Work",
    "WorkAgency",
    "WorksFilters",
    "WorksResource",
]
