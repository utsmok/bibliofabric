"""bibliofabric.icite: Python interface for the NIH iCite API."""

from . import export as _export  # registers as_record adapters
from ._async.client import ICiteClient
from ._async.pubs import PubsResource
from ._sync.client import ICiteSyncClient
from ._sync.pubs import PubsSyncResource
from .config import ICiteSettings
from .models import (
    Author,
    Publication,
)

__all__ = [
    "Author",
    "ICiteClient",
    "ICiteSettings",
    "ICiteSyncClient",
    "Publication",
    "PubsResource",
    "PubsSyncResource",
]
