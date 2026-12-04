"""bibliofabric.jufo: Python interface for the JUFO publication channel REST API.

Wraps the v1.1 routes and the richer v2.0 surface (``client.v2``) of the
database behind the Finnish Publication Forum (Julkaisufoorumi)
classification.
"""

from ._async.channels import ChannelsResource
from ._async.client import JufoClient
from ._async.resources import (
    BookPublishersResource,
    ConferencesResource,
    JournalsResource,
)
from ._async.v2 import V2Api, V2ChannelsResource, V2SearchResource
from ._sync.channels import ChannelsSyncResource
from ._sync.client import JufoSyncClient
from ._sync.resources import (
    BookPublishersSyncResource,
    ConferencesSyncResource,
    JournalsSyncResource,
)
from ._sync.v2 import SyncV2Api, V2ChannelsSyncResource, V2SearchSyncResource
from .config import JufoSettings
from .dump import iter_dump_records
from .filters import (
    BookPublisherFilters,
    ChannelFilters,
    ConferenceFilters,
    JournalFilters,
    V2SearchFilters,
)
from .models import (
    Channel,
    ChannelHit,
    IdentifiedObject,
    V2Channel,
    V2External,
    V2License,
    V2OAInfo,
)

__all__ = [
    "BookPublisherFilters",
    "BookPublishersResource",
    "BookPublishersSyncResource",
    "Channel",
    "ChannelFilters",
    "ChannelHit",
    "ChannelsResource",
    "ChannelsSyncResource",
    "ConferenceFilters",
    "ConferencesResource",
    "ConferencesSyncResource",
    "IdentifiedObject",
    "iter_dump_records",
    "JournalFilters",
    "JournalsResource",
    "JournalsSyncResource",
    "JufoClient",
    "JufoSettings",
    "JufoSyncClient",
    "SyncV2Api",
    "V2Api",
    "V2Channel",
    "V2ChannelsResource",
    "V2ChannelsSyncResource",
    "V2External",
    "V2License",
    "V2OAInfo",
    "V2SearchFilters",
    "V2SearchResource",
    "V2SearchSyncResource",
]
