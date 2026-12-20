"""bibliofabric.ukrigtr: Python interface for the UKRI Gateway to Research GTR-3 API."""

from ._async.client import UKRIGTR_API_BASE_URL, UkriGtrClient
from ._async.v3 import (
    GtrV3,
    V3AwardsResource,
    V3OrganisationsResource,
    V3OutcomesResource,
    V3PersonsResource,
)
from ._sync.client import UkriGtrSyncClient
from ._sync.v3 import (
    SyncGtrV3,
    V3AwardsSyncResource,
    V3OrganisationsSyncResource,
    V3OutcomesSyncResource,
    V3PersonsSyncResource,
)
from .config import UkriGtrSettings
from .filters import V3AwardFilters, V3OrganisationFilters, V3OutcomeFilters
from .models import (
    V3Award,
    V3AwardOutcomes,
    V3Metadata,
    V3Organisation,
    V3Outcome,
    V3Person,
)

__all__ = [
    "GtrV3",
    "SyncGtrV3",
    "UKRIGTR_API_BASE_URL",
    "UkriGtrClient",
    "UkriGtrSettings",
    "UkriGtrSyncClient",
    "V3Award",
    "V3AwardFilters",
    "V3AwardOutcomes",
    "V3AwardsResource",
    "V3AwardsSyncResource",
    "V3Metadata",
    "V3Organisation",
    "V3OrganisationFilters",
    "V3OrganisationsResource",
    "V3OrganisationsSyncResource",
    "V3Outcome",
    "V3OutcomeFilters",
    "V3OutcomesResource",
    "V3OutcomesSyncResource",
    "V3Person",
    "V3PersonsResource",
    "V3PersonsSyncResource",
]
