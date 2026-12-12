"""bibliofabric.dblp: Python interface for the DBLP search API."""

from . import export as _export  # registers as_record adapters
from ._async.client import DblpClient
from ._async.resources import (
    AuthorsResource,
    PublicationsResource,
    RecordsResource,
    VenuesResource,
)
from ._sync.client import DblpSyncClient
from ._sync.resources import (
    AuthorsSyncResource,
    PublicationsSyncResource,
    RecordsSyncResource,
    VenuesSyncResource,
)
from .config import DblpSettings
from .dialect import (
    DBLP_API_BASE_URL,
    DBLP_ITERATE_PAGE_SIZE,
    DBLP_MAX_PAGE_SIZE,
    record_key,
)
from .models import (
    Author,
    AuthorRef,
    Completion,
    PersonNote,
    Publication,
    PublicationRecord,
    Venue,
)
from .record import parse_record

__all__ = [
    "DBLP_API_BASE_URL",
    "DBLP_ITERATE_PAGE_SIZE",
    "DBLP_MAX_PAGE_SIZE",
    "Author",
    "AuthorRef",
    "AuthorsResource",
    "AuthorsSyncResource",
    "Completion",
    "DblpClient",
    "DblpSettings",
    "DblpSyncClient",
    "PersonNote",
    "Publication",
    "PublicationRecord",
    "PublicationsResource",
    "PublicationsSyncResource",
    "RecordsResource",
    "RecordsSyncResource",
    "Venue",
    "VenuesResource",
    "VenuesSyncResource",
    "parse_record",
    "record_key",
]
