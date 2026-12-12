"""bibliofabric.wanfang: Python interface for the Wanfang Data open search API."""

from . import export as _export  # registers as_record adapters
from ._async.client import WanfangClient
from ._async.resources import sort_request
from ._async.works import WorksResource
from ._sync.client import WanfangSyncClient
from ._sync.works import WorksSyncResource
from .config import WanfangSettings
from .dialect import DEFAULT_COLLECTIONS, DEFAULT_RETURNED_FIELDS
from .models import (
    ResourceType,
    WanfangFilter,
    WanfangFilters,
    WanfangWork,
    field_value,
    work_url,
)

__all__ = [
    "DEFAULT_COLLECTIONS",
    "DEFAULT_RETURNED_FIELDS",
    "ResourceType",
    "WanfangClient",
    "WanfangFilter",
    "WanfangFilters",
    "WanfangSettings",
    "WanfangSyncClient",
    "WanfangWork",
    "WorksResource",
    "WorksSyncResource",
    "field_value",
    "sort_request",
    "work_url",
]
