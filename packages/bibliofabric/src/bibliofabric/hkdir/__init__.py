"""bibliofabric.hkdir: Python interface for the DBH kanalregister API."""

from ._async.client import HkdirClient
from ._async.resources import (
    JournalLevelsResource,
    JournalsResource,
    PublisherLevelsResource,
    PublishersResource,
)
from ._sync.client import HkdirSyncClient
from ._sync.resources import (
    JournalLevelsSyncResource,
    JournalsSyncResource,
    PublisherLevelsSyncResource,
    PublishersSyncResource,
)
from .config import HkdirSettings
from .dialect import HKDIR_API_BASE_URL
from .filters import DbhFilter, DbhFilterSet
from .models import Journal, JournalLevel, Publisher, PublisherLevel
from .table_csv import iter_table_csv

__all__ = [
    "DbhFilter",
    "DbhFilterSet",
    "HKDIR_API_BASE_URL",
    "HkdirClient",
    "HkdirSettings",
    "HkdirSyncClient",
    "iter_table_csv",
    "Journal",
    "JournalLevel",
    "JournalLevelsResource",
    "JournalLevelsSyncResource",
    "JournalsResource",
    "JournalsSyncResource",
    "Publisher",
    "PublisherLevel",
    "PublisherLevelsResource",
    "PublisherLevelsSyncResource",
    "PublishersResource",
    "PublishersSyncResource",
]
