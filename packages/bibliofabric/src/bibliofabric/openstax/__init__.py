"""bibliofabric.openstax: Python interface for the OpenStax CMS book catalog."""

from . import export as _export  # registers as_record adapters
from ._async.client import OpenStaxClient
from ._async.resources import BooksResource
from ._sync.client import OpenStaxSyncClient
from ._sync.resources import BooksSyncResource
from .config import OpenStaxSettings
from .filters import BookFilters
from .models import (
    AuthorBlock,
    Book,
    BookAuthor,
    BookCategory,
    BookResource,
    BookSubject,
    K12BookSubject,
    PageMeta,
    Translation,
    TranslationBlock,
    Video,
    VideoBlock,
)

__all__ = [
    "Book",
    "AuthorBlock",
    "BookAuthor",
    "BookCategory",
    "BookFilters",
    "BookResource",
    "BooksResource",
    "BooksSyncResource",
    "BookSubject",
    "K12BookSubject",
    "OpenStaxClient",
    "OpenStaxSettings",
    "OpenStaxSyncClient",
    "PageMeta",
    "Translation",
    "TranslationBlock",
    "Video",
    "VideoBlock",
]
