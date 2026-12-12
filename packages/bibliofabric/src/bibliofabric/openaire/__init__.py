"""bibliofabric.openaire: Python interface for the OpenAIRE Graph and Scholexplorer APIs."""

from . import export as _export  # registers as_record adapters
from ._async.client import OpenAireClient
from ._async.resources import (
    DataSourcesResource,
    LinksResource,
    OrganizationsResource,
    PersonsResource,
    ProjectsResource,
    ResearchProductsResource,
    ScholixResource,
)
from ._sync.client import OpenAireSyncClient
from ._sync.resources import (
    DataSourcesSyncResource,
    LinksSyncResource,
    OrganizationsSyncResource,
    PersonsSyncResource,
    ProjectsSyncResource,
    ResearchProductsSyncResource,
    ScholixSyncResource,
)
from .config import OpenAireSettings
from .filters import (
    DataSourcesFilters,
    LinksFilters,
    OrganizationsFilters,
    PersonsFilters,
    ProjectsFilters,
    ResearchProductsFilters,
    ScholixFilters,
)
from .models import (
    BaseEntity,
    DataSource,
    Organization,
    Person,
    Project,
    Relation,
    RelationInfo,
    ResearchProduct,
    ScholixLinkProvider,
    ScholixPublisher,
    ScholixRelationship,
    ScholixRelationshipType,
)
from .relations import (
    RELATION_INVERSES,
    RelationName,
    relation_inverse,
)

__all__ = [
    "OpenAireClient",
    "OpenAireSettings",
    "OpenAireSyncClient",
    "BaseEntity",
    "DataSourcesFilters",
    "DataSource",
    "DataSourcesResource",
    "LinksFilters",
    "LinksResource",
    "Organization",
    "OrganizationsFilters",
    "OrganizationsResource",
    "Person",
    "PersonsFilters",
    "PersonsResource",
    "Project",
    "ProjectsFilters",
    "ProjectsResource",
    "RELATION_INVERSES",
    "Relation",
    "RelationInfo",
    "RelationName",
    "ResearchProduct",
    "ResearchProductsFilters",
    "ResearchProductsResource",
    "relation_inverse",
    "ScholixFilters",
    "ScholixLinkProvider",
    "ScholixPublisher",
    "ScholixRelationship",
    "ScholixRelationshipType",
    "ScholixResource",
    "DataSourcesSyncResource",
    "LinksSyncResource",
    "OrganizationsSyncResource",
    "PersonsSyncResource",
    "ProjectsSyncResource",
    "ResearchProductsSyncResource",
    "ScholixSyncResource",
]
