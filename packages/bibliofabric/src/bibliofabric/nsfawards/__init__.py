"""bibliofabric.nsfawards: Python interface for the NSF Award Search APIs."""

from ._async.awards import AwardsResource
from ._async.client import NsfAwardsClient
from ._async.exports import ExportsResource
from ._async.lookups import LookupsResource
from ._sync.awards import AwardsSyncResource
from ._sync.client import NsfAwardsSyncClient
from ._sync.exports import ExportsSyncResource
from ._sync.lookups import LookupsSyncResource
from .config import NsfAwardsSettings
from .dialect import (
    NSFAWARDS_API_BASE_URL,
    NSFAWARDS_DIALECT,
    NSFAWARDS_ITERATE_PAGE_SIZE,
    NSFAWARDS_MAX_OFFSET,
    NSFAWARDS_MAX_PAGE_SIZE,
    NSFAWARDS_MAX_WINDOW,
    SORT_FIELDS,
)
from .export_zip import iter_export_awards
from .filters import AwardFilters
from .models import (
    Award,
    CodeNameMap,
    CongressionalDistricts,
    ExportAward,
    ExportFile,
    ExportFund,
    ExportInstitution,
    ExportObligation,
    ExportPerformanceSite,
    ExportPrincipalInvestigator,
    ExportProgramElement,
    Institution,
    JournalArticle,
    PrincipalInvestigator,
    Program,
    ProgramElement,
    ProgramReference,
    RefineBucket,
    RefineResponse,
    S3FileList,
    ServiceNotification,
)

__all__ = [
    "Award",
    "AwardFilters",
    "AwardsResource",
    "AwardsSyncResource",
    "CodeNameMap",
    "CongressionalDistricts",
    "ExportAward",
    "ExportFile",
    "ExportFund",
    "ExportInstitution",
    "ExportObligation",
    "ExportPerformanceSite",
    "ExportPrincipalInvestigator",
    "ExportProgramElement",
    "ExportsResource",
    "ExportsSyncResource",
    "Institution",
    "JournalArticle",
    "LookupsResource",
    "LookupsSyncResource",
    "NSFAWARDS_API_BASE_URL",
    "NSFAWARDS_DIALECT",
    "NSFAWARDS_ITERATE_PAGE_SIZE",
    "NSFAWARDS_MAX_OFFSET",
    "NSFAWARDS_MAX_PAGE_SIZE",
    "NSFAWARDS_MAX_WINDOW",
    "NsfAwardsClient",
    "NsfAwardsSettings",
    "NsfAwardsSyncClient",
    "PrincipalInvestigator",
    "Program",
    "ProgramElement",
    "ProgramReference",
    "RefineBucket",
    "RefineResponse",
    "S3FileList",
    "SORT_FIELDS",
    "ServiceNotification",
    "iter_export_awards",
]
