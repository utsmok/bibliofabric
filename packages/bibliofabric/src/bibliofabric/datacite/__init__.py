"""bibliofabric.datacite: Python interface for the DataCite REST API."""

from . import export as _export  # registers as_record adapters
from ._async.client import DataCiteClient
from ._async.dois import ActivitiesResource, DoisResource
from ._async.events import EventsResource
from ._async.graphql import GraphqlResource
from ._async.registry import (
    ClientPrefixesResource,
    ClientsResource,
    PrefixesResource,
    ProviderPrefixesResource,
    ProvidersResource,
    RepositoriesResource,
)
from ._sync.client import DataCiteSyncClient
from ._sync.dois import ActivitiesSyncResource, DoisSyncResource
from ._sync.events import EventsSyncResource
from ._sync.graphql import GraphqlSyncResource
from ._sync.registry import (
    ClientPrefixesSyncResource,
    ClientsSyncResource,
    PrefixesSyncResource,
    ProviderPrefixesSyncResource,
    ProvidersSyncResource,
    RepositoriesSyncResource,
)
from .config import DataCiteSettings
from .dialect import (
    DATACITE_ACCOUNT_SORT_OPTIONS,
    DATACITE_API_BASE_URL,
    DATACITE_EVENT_SORT_OPTIONS,
    DATACITE_MAX_PAGE_SIZE,
    DATACITE_SORT_OPTIONS,
)
from .filters import (
    ClientFilters,
    ClientPrefixFilters,
    DoiFilters,
    EventFilters,
    PrefixFilters,
    ProviderFilters,
    ProviderPrefixFilters,
    RepositoryFilters,
)
from .models import (
    DataCiteActivity,
    DataCiteClientPrefix,
    DataCiteClientRecord,
    DataCiteDoi,
    DataCiteEvent,
    DataCitePrefix,
    DataCiteProvider,
    DataCiteProviderPrefix,
    DataCiteRepository,
    DataCiteTotals,
    resource_ids,
)

__all__ = [
    "ActivitiesResource",
    "ActivitiesSyncResource",
    "ClientFilters",
    "ClientPrefixFilters",
    "ClientPrefixesResource",
    "ClientPrefixesSyncResource",
    "ClientsResource",
    "ClientsSyncResource",
    "DATACITE_API_BASE_URL",
    "DATACITE_MAX_PAGE_SIZE",
    "DATACITE_ACCOUNT_SORT_OPTIONS",
    "DATACITE_EVENT_SORT_OPTIONS",
    "DATACITE_SORT_OPTIONS",
    "DoiFilters",
    "DoisResource",
    "DoisSyncResource",
    "EventFilters",
    "EventsResource",
    "EventsSyncResource",
    "GraphqlResource",
    "GraphqlSyncResource",
    "PrefixFilters",
    "PrefixesResource",
    "PrefixesSyncResource",
    "ProviderFilters",
    "ProviderPrefixFilters",
    "ProviderPrefixesResource",
    "ProviderPrefixesSyncResource",
    "ProvidersResource",
    "ProvidersSyncResource",
    "RepositoriesResource",
    "RepositoriesSyncResource",
    "RepositoryFilters",
    "resource_ids",
    "DataCiteActivity",
    "DataCiteClient",
    "DataCiteClientPrefix",
    "DataCiteClientRecord",
    "DataCiteDoi",
    "DataCiteEvent",
    "DataCitePrefix",
    "DataCiteProvider",
    "DataCiteProviderPrefix",
    "DataCiteRepository",
    "DataCiteSettings",
    "DataCiteSyncClient",
    "DataCiteTotals",
]
