"""bibliofabric.osfpreprints: Python interface for the OSF Preprints API."""

from . import export as _export  # registers as_record adapters
from ._async.client import OsfPreprintsClient
from ._async.preprints import PreprintsResource
from ._async.providers import ProvidersResource
from ._sync.client import OsfPreprintsSyncClient
from ._sync.preprints import PreprintsSyncResource
from ._sync.providers import ProvidersSyncResource
from .config import OsfPreprintsSettings
from .dialect import (
    OSF_DIALECT,
    OSF_MAX_PAGE_SIZE,
    OSFPREPRINTS_API_BASE_URL,
    PREPRINT_SORT_OPTIONS,
    PROVIDERS_DIALECT,
    PROVIDERS_MAX_PAGE_SIZE,
)
from .filters import PreprintFilters, ProviderFilters
from .models import (
    OsfCitation,
    OsfCitationAuthor,
    OsfCitationStyle,
    OsfContributor,
    OsfFile,
    OsfFooterLink,
    OsfIdentifier,
    OsfInstitution,
    OsfLicense,
    OsfLicenseRecord,
    OsfLinkedId,
    OsfModel,
    OsfModerator,
    OsfPreprint,
    OsfPreprintProvider,
    OsfRelationship,
    OsfResource,
    OsfReviewAction,
    OsfStyledCitation,
    OsfSubject,
    OsfSubjectRef,
    OsfSubscription,
    OsfTaxonomy,
    OsfTaxonomyRef,
    OsfWithdrawRequest,
    relationship_ids,
)

__all__ = [
    "OSF_DIALECT",
    "OSF_MAX_PAGE_SIZE",
    "OSFPREPRINTS_API_BASE_URL",
    "OsfCitation",
    "OsfCitationAuthor",
    "OsfCitationStyle",
    "OsfContributor",
    "OsfFile",
    "OsfFooterLink",
    "OsfIdentifier",
    "OsfInstitution",
    "OsfLicense",
    "OsfLicenseRecord",
    "OsfLinkedId",
    "OsfModel",
    "OsfModerator",
    "OsfPreprint",
    "OsfPreprintProvider",
    "OsfPreprintsClient",
    "OsfPreprintsSettings",
    "OsfPreprintsSyncClient",
    "OsfRelationship",
    "OsfResource",
    "OsfReviewAction",
    "OsfStyledCitation",
    "OsfSubject",
    "OsfSubjectRef",
    "OsfSubscription",
    "OsfTaxonomy",
    "OsfTaxonomyRef",
    "OsfWithdrawRequest",
    "PREPRINT_SORT_OPTIONS",
    "PreprintFilters",
    "PreprintsResource",
    "PreprintsSyncResource",
    "ProviderFilters",
    "ProvidersResource",
    "ProvidersSyncResource",
    "PROVIDERS_DIALECT",
    "PROVIDERS_MAX_PAGE_SIZE",
    "relationship_ids",
]
