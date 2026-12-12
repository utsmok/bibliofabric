"""bibliofabric.core: Python interface for the CORE API v3."""

from . import export as _export  # registers as_record adapters
from ._async.client import CoreClient
from ._async.data_providers import DataProvidersResource
from ._async.discovery import DiscoveryResource, RecommendationsResource
from ._async.journals import JournalsResource
from ._async.outputs import OutputsResource
from ._async.works import WorksResource
from ._sync.client import CoreSyncClient
from ._sync.data_providers import DataProvidersSyncResource
from ._sync.discovery import DiscoverySyncResource, RecommendationsSyncResource
from ._sync.journals import JournalsSyncResource
from ._sync.outputs import OutputsSyncResource
from ._sync.works import WorksSyncResource
from .config import CORE_API_BASE_URL, CoreSettings
from .models import (
    Author,
    DataProvider,
    DataProviderLocation,
    DataProviderStats,
    DiscoveryResult,
    Identifier,
    Journal,
    JournalStats,
    JournalSummary,
    Language,
    Link,
    Output,
    OutputStats,
    RecommendationRequest,
    Reference,
    Work,
    WorkStats,
)

__all__ = [
    "CORE_API_BASE_URL",
    "Author",
    "CoreClient",
    "CoreSettings",
    "CoreSyncClient",
    "DataProvider",
    "DataProviderLocation",
    "DataProviderStats",
    "DataProvidersResource",
    "DataProvidersSyncResource",
    "DiscoveryResource",
    "DiscoveryResult",
    "DiscoverySyncResource",
    "Identifier",
    "Journal",
    "JournalStats",
    "JournalSummary",
    "JournalsResource",
    "JournalsSyncResource",
    "Language",
    "Link",
    "Output",
    "OutputStats",
    "OutputsResource",
    "OutputsSyncResource",
    "RecommendationRequest",
    "RecommendationsResource",
    "RecommendationsSyncResource",
    "Reference",
    "Work",
    "WorkStats",
    "WorksResource",
    "WorksSyncResource",
]
