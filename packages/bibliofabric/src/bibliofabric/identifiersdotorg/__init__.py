"""bibliofabric.identifiersdotorg: Python interface for Identifiers.org."""

from ._async.client import IdentifiersDotOrgClient
from ._async.institutions import InstitutionsResource
from ._async.locations import LocationsResource
from ._async.namespaces import NamespacesResource
from ._async.resources import ResourcesResource
from ._sync.client import IdentifiersDotOrgSyncClient
from ._sync.institutions import InstitutionsSyncResource
from ._sync.locations import LocationsSyncResource
from ._sync.namespaces import NamespacesSyncResource
from ._sync.resources import ResourcesSyncResource
from .config import IdentifiersDotOrgSettings
from .dataset import iter_resolver_dataset
from .dialect import (
    IDORG_DIALECT,
    REGISTRY_API_BASE_URL,
    REGISTRY_DEFAULT_PAGE_SIZE,
    REGISTRY_ITERATE_PAGE_SIZE,
    REGISTRY_MAX_PAGE_SIZE,
    RESOLVER_API_BASE_URL,
    RESOLVER_DATASET_URL,
)
from .models import (
    Deprecation,
    Institution,
    Location,
    Namespace,
    NamespaceUsage,
    Recommendation,
    RegistryResource,
    Resolution,
    ResolutionPayload,
    ResolvedResource,
    ReverseMatch,
    ReverseMatches,
)

__all__ = [
    "Deprecation",
    "IDORG_DIALECT",
    "IdentifiersDotOrgClient",
    "IdentifiersDotOrgSettings",
    "IdentifiersDotOrgSyncClient",
    "Institution",
    "InstitutionsResource",
    "InstitutionsSyncResource",
    "Location",
    "LocationsResource",
    "LocationsSyncResource",
    "Namespace",
    "NamespaceUsage",
    "NamespacesResource",
    "NamespacesSyncResource",
    "REGISTRY_API_BASE_URL",
    "REGISTRY_DEFAULT_PAGE_SIZE",
    "REGISTRY_ITERATE_PAGE_SIZE",
    "REGISTRY_MAX_PAGE_SIZE",
    "RESOLVER_API_BASE_URL",
    "RESOLVER_DATASET_URL",
    "Recommendation",
    "RegistryResource",
    "Resolution",
    "ResolutionPayload",
    "ResolvedResource",
    "ResourcesResource",
    "ResourcesSyncResource",
    "ReverseMatch",
    "ReverseMatches",
    "iter_resolver_dataset",
]
