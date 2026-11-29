"""bibliofabric.crossref: Python interface for the Crossref REST API."""

from ._async.client import CrossrefClient
from ._async.datacitations import DataCitationsResource
from ._async.funders import FundersResource, FunderWorksResource
from ._async.journals import JournalsResource
from ._async.licenses import LicensesResource
from ._async.members import MembersResource
from ._async.prefixes import PrefixesResource
from ._async.types import TypesResource
from ._async.works import WorksResource
from ._sync.client import CrossrefSyncClient
from ._sync.datacitations import DataCitationsSyncResource
from ._sync.funders import FundersSyncResource, FunderWorksSyncResource
from ._sync.journals import JournalsSyncResource
from ._sync.licenses import LicensesSyncResource
from ._sync.members import MembersSyncResource
from ._sync.prefixes import PrefixesSyncResource
from ._sync.types import TypesSyncResource
from ._sync.works import WorksSyncResource
from .config import CrossrefSettings
from .filters import FunderFilters, MemberFilters, WorksFilters
from .models import (
    Agency,
    Contributor,
    CrossrefDate,
    CrossrefType,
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
    "Contributor",
    "CrossrefDate",
    "CrossrefType",
    "DataCitation",
    "DataCitationEnd",
    "DataCitationsResource",
    "Funder",
    "FunderFilters",
    "FunderRef",
    "FunderWorksResource",
    "FundersResource",
    "IssnType",
    "Journal",
    "JournalsResource",
    "License",
    "LicenseRef",
    "LicensesResource",
    "Member",
    "MemberFilters",
    "MembersResource",
    "Prefix",
    "PrefixesResource",
    "CrossrefClient",
    "CrossrefSettings",
    "CrossrefSyncClient",
    "DataCitationsSyncResource",
    "FunderWorksSyncResource",
    "FundersSyncResource",
    "JournalsSyncResource",
    "LicensesSyncResource",
    "MembersSyncResource",
    "PrefixesSyncResource",
    "TypesSyncResource",
    "WorksSyncResource",
    "TypesResource",
    "UpdateTo",
    "Work",
    "WorkAgency",
    "WorksFilters",
    "WorksResource",
]
