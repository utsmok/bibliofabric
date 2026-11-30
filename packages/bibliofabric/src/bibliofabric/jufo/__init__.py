"""bibliofabric.jufo: Python interface for the JUFO publication channel REST API v1.1."""

from ._async.channels import ChannelsResource
from ._async.client import JufoClient
from ._async.resources import (
    BookPublishersResource,
    ConferencesResource,
    JournalsResource,
)
from ._sync.channels import ChannelsSyncResource
from ._sync.client import JufoSyncClient
from ._sync.resources import (
    BookPublishersSyncResource,
    ConferencesSyncResource,
    JournalsSyncResource,
)
from .config import JufoSettings
from .dump import iter_dump_records
from .filters import (
    BookPublisherFilters,
    ChannelFilters,
    ConferenceFilters,
    JournalFilters,
)
from .models import Channel, ChannelHit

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
    "iter_dump_records",
    "JournalFilters",
    "JournalsResource",
    "JournalsSyncResource",
    "JufoClient",
    "JufoSettings",
    "JufoSyncClient",
]
