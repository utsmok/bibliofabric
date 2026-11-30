"""bibliofabric.nihreporter: Python interface for the NIH RePORTER API v2."""

from ._async.client import NihReporterClient
from ._async.projects import ProjectsResource
from ._async.publications import PublicationsResource
from ._sync.client import NihReporterSyncClient
from ._sync.projects import ProjectsSyncResource
from ._sync.publications import PublicationsSyncResource
from .config import NihReporterSettings
from .dialect import (
    NIHREPORTER_API_BASE_URL,
    NIHREPORTER_DIALECT,
    NIHREPORTER_MAX_PAGE_SIZE,
    NIHREPORTER_PAGE_SIZE,
    PROJECTS_DIALECT,
    PROJECTS_MAX_OFFSET,
    PUBLICATIONS_MAX_OFFSET,
)
from .filters import (
    AdvancedTextSearch,
    AmountRange,
    DateRange,
    NameCriteria,
    ProjectFilters,
    ProjectNumSplit,
    PublicationFilters,
    SpendingCategoriesCriteria,
    StudySectionCriteria,
)
from .models import (
    AgencyIc,
    AgencyIcAdmin,
    AgencyIcFunding,
    FullStudySection,
    GeoLocation,
    Organization,
    OrganizationType,
    PrincipalInvestigator,
    ProgramOfficer,
    Project,
    Publication,
)

__all__ = [
    "AgencyIc",
    "AgencyIcAdmin",
    "AgencyIcFunding",
    "AdvancedTextSearch",
    "AmountRange",
    "DateRange",
    "FullStudySection",
    "GeoLocation",
    "NameCriteria",
    "NIHREPORTER_API_BASE_URL",
    "NIHREPORTER_DIALECT",
    "NIHREPORTER_MAX_PAGE_SIZE",
    "NIHREPORTER_PAGE_SIZE",
    "Organization",
    "OrganizationType",
    "PUBLICATIONS_MAX_OFFSET",
    "PrincipalInvestigator",
    "ProgramOfficer",
    "Project",
    "ProjectFilters",
    "PROJECTS_DIALECT",
    "PROJECTS_MAX_OFFSET",
    "ProjectsResource",
    "ProjectsSyncResource",
    "ProjectNumSplit",
    "Publication",
    "PublicationFilters",
    "PublicationsResource",
    "PublicationsSyncResource",
    "NihReporterClient",
    "NihReporterSettings",
    "NihReporterSyncClient",
    "SpendingCategoriesCriteria",
    "StudySectionCriteria",
]
