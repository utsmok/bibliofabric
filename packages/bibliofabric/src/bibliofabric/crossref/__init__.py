"""bibliofabric.crossref: Python interface for the Crossref REST API."""

from . import export as _export  # registers as_record adapters
from ._async.client import CrossrefClient
from ._async.datacitations import DataCitationsResource
from ._async.funders import FundersResource, FunderWorksResource
from ._async.journals import JournalsResource
from ._async.licenses import LicensesResource
from ._async.members import MembersResource
from ._async.prefixes import PrefixesResource
from ._async.retraction_watch import RetractionWatchResource
from ._async.types import TypesResource
from ._async.works import WorksResource
from ._sync.client import CrossrefSyncClient
from ._sync.datacitations import DataCitationsSyncResource
from ._sync.funders import FundersSyncResource, FunderWorksSyncResource
from ._sync.journals import JournalsSyncResource
from ._sync.licenses import LicensesSyncResource
from ._sync.members import MembersSyncResource
from ._sync.prefixes import PrefixesSyncResource
from ._sync.retraction_watch import RetractionWatchSyncResource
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
    RetractionWatchRecord,
    UpdateTo,
    Work,
    WorkAgency,
)
from .retraction_watch import (
    REQUIRED_COLUMNS,
    RETRACTION_WATCH_CSV_URL,
    RETRACTION_WATCH_LABS_URL,
    RetractionWatchCsvReader,
    group_retractions_by_doi,
    iter_retraction_watch_rows,
    parse_retraction_watch,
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
    "RETRACTION_WATCH_CSV_URL",
    "RETRACTION_WATCH_LABS_URL",
    "REQUIRED_COLUMNS",
    "RetractionWatchCsvReader",
    "RetractionWatchRecord",
    "RetractionWatchResource",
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
    "RetractionWatchSyncResource",
    "TypesSyncResource",
    "WorksSyncResource",
    "TypesResource",
    "UpdateTo",
    "Work",
    "WorkAgency",
    "WorksFilters",
    "WorksResource",
    "group_retractions_by_doi",
    "iter_retraction_watch_rows",
    "parse_retraction_watch",
]
