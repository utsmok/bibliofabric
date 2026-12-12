"""bibliofabric.openlibrary: Python interface for the Open Library read API."""

from . import export as _export  # registers as_record adapters
from ._async.client import OpenLibraryClient
from ._async.covers import CoversResource
from ._async.resources import (
    AuthorsResource,
    BooksResource,
    EditionsResource,
    OpenLibraryResource,
    SubjectsResource,
    WorksResource,
)
from ._sync.client import OpenLibrarySyncClient
from ._sync.covers import CoversSyncResource
from ._sync.resources import (
    AuthorsSyncResource,
    BooksSyncResource,
    EditionsSyncResource,
    OpenLibrarySyncResource,
    SubjectsSyncResource,
    WorksSyncResource,
)
from .config import OpenLibrarySettings
from .filters import AuthorFilters, SubjectFilters, WorkFilters
from .ids import normalize_olid, normalize_subject_slug
from .models import (
    Author,
    AuthorRole,
    Contributor,
    Edition,
    Excerpt,
    NameRef,
    Subject,
    SubjectAuthor,
    SubjectWork,
    Timestamp,
    TypeKey,
    Work,
    WorkRef,
)

__all__ = [
    "Author",
    "AuthorFilters",
    "AuthorRole",
    "AuthorsResource",
    "AuthorsSyncResource",
    "BooksResource",
    "BooksSyncResource",
    "Contributor",
    "CoversResource",
    "CoversSyncResource",
    "Edition",
    "EditionsResource",
    "EditionsSyncResource",
    "Excerpt",
    "NameRef",
    "normalize_olid",
    "normalize_subject_slug",
    "OpenLibraryClient",
    "OpenLibraryResource",
    "OpenLibrarySettings",
    "OpenLibrarySyncClient",
    "OpenLibrarySyncResource",
    "Subject",
    "SubjectAuthor",
    "SubjectFilters",
    "SubjectsResource",
    "SubjectsSyncResource",
    "SubjectWork",
    "Timestamp",
    "TypeKey",
    "Work",
    "WorkFilters",
    "WorksResource",
    "WorksSyncResource",
    "WorkRef",
]
