"""bibliofabric.opentextbooklibrary: Python interface for the Open Textbook Library API."""

from . import export as _export  # registers as_record adapters
from ._async.client import OpenTextbookLibraryClient
from ._async.subjects import SubjectsResource
from ._async.textbooks import TextbooksResource
from ._sync.client import OpenTextbookLibrarySyncClient
from ._sync.subjects import SubjectsSyncResource
from ._sync.textbooks import TextbooksSyncResource
from .config import OpenTextbookLibrarySettings
from .filters import TextbookFilters
from .models import (
    FormatPrice,
    Subject,
    Textbook,
    TextbookContributor,
    TextbookFormat,
    TextbookPublisher,
    TextbookReview,
    TextbookSubject,
)

__all__ = [
    "FormatPrice",
    "OpenTextbookLibraryClient",
    "OpenTextbookLibrarySettings",
    "OpenTextbookLibrarySyncClient",
    "Subject",
    "SubjectsResource",
    "SubjectsSyncResource",
    "Textbook",
    "TextbookContributor",
    "TextbookFilters",
    "TextbookFormat",
    "TextbookPublisher",
    "TextbookReview",
    "TextbookSubject",
    "TextbooksResource",
    "TextbooksSyncResource",
]
