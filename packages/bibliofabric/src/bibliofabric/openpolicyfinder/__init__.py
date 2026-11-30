"""bibliofabric.openpolicyfinder: Python interface for the Jisc Open Policy Finder API."""

from . import models
from ._async.client import OpenPolicyFinderClient
from ._async.object_ids import ObjectIdsResource
from ._async.resources import (
    FunderGroupsResource,
    FundersResource,
    JournalsResource,
    PoliciesResource,
    PublishersResource,
    RepositoriesResource,
)
from ._sync.client import OpenPolicyFinderSyncClient
from ._sync.object_ids import ObjectIdsSyncResource
from ._sync.resources import (
    FunderGroupsSyncResource,
    FundersSyncResource,
    JournalsSyncResource,
    PoliciesSyncResource,
    PublishersSyncResource,
    RepositoriesSyncResource,
)
from .config import OpenPolicyFinderSettings
from .dialect import (
    ITEM_TYPES,
    MAX_OFFSET_RECORDS,
    OBJECT_IDS_MAX_PAGE_SIZE,
    OPENPOLICYFINDER_API_BASE_URL,
    RETRIEVE_BY_ID_PATH,
    RETRIEVE_PATH,
)
from .filters import (
    FunderFilters,
    PublicationFilters,
    PublisherFilters,
    PublisherPolicyFilters,
    RepositoryFilters,
)
from .models import (
    Funder,
    FunderGroup,
    ObjectIdEntry,
    Publication,
    Publisher,
    PublisherPolicy,
    Repository,
)

__all__ = [
    "ITEM_TYPES",
    "MAX_OFFSET_RECORDS",
    "OBJECT_IDS_MAX_PAGE_SIZE",
    "OPENPOLICYFINDER_API_BASE_URL",
    "Funder",
    "FunderFilters",
    "FunderGroup",
    "FunderGroupsResource",
    "FunderGroupsSyncResource",
    "FundersResource",
    "FundersSyncResource",
    "ObjectIdEntry",
    "ObjectIdsResource",
    "ObjectIdsSyncResource",
    "OpenPolicyFinderClient",
    "OpenPolicyFinderSettings",
    "OpenPolicyFinderSyncClient",
    "Publication",
    "PublicationFilters",
    "JournalsResource",
    "JournalsSyncResource",
    "PoliciesResource",
    "PoliciesSyncResource",
    "Publisher",
    "PublisherFilters",
    "PublisherPolicy",
    "PublisherPolicyFilters",
    "PublishersResource",
    "PublishersSyncResource",
    "RETRIEVE_BY_ID_PATH",
    "RETRIEVE_PATH",
    "RepositoriesResource",
    "RepositoriesSyncResource",
    "Repository",
    "RepositoryFilters",
    "models",
]
