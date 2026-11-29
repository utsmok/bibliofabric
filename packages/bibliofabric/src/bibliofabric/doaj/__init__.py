"""bibliofabric.doaj: Python interface for the DOAJ API v4."""

from bibliofabric import Page
from bibliofabric.exceptions import (
    APIError,
    AuthError,
    BibliofabricError,
    ConfigurationError,
    NetworkError,
    NotFoundError,
    RateLimitError,
    TimeoutError,
    ValidationError,
)

from ._async.articles import ArticlesClient
from ._async.base import DoajResourceClient, quote_query
from ._async.client import DoajClient
from ._async.journals import JournalsClient
from ._sync.articles import ArticlesSyncClient
from ._sync.base import DoajResourceSyncClient
from ._sync.client import DoajSyncClient
from ._sync.journals import JournalsSyncClient
from .config import DoajSettings, get_settings
from .dialect import (
    DOAJ_API_BASE_URL,
    DOAJ_DEFAULT_PAGE_SIZE,
    DOAJ_DIALECT,
    DOAJ_ITERATE_PAGE_SIZE,
    DOAJ_JOURNAL_CSV_URL,
    DOAJ_MAX_OFFSET,
    DOAJ_MAX_PAGE_SIZE,
)
from .filters import doi_query, issn_query
from .journal_csv import iter_journal_csv
from .models import (
    Admin,
    Apc,
    Article,
    ArticleBibjson,
    ArticleDisplay,
    ArticleJournal,
    Author,
    Copyright,
    DepositPolicy,
    Editorial,
    Identifier,
    Journal,
    JournalBibjson,
    JournalPublisher,
    License,
    Link,
    OtherCharges,
    PidScheme,
    Plagiarism,
    Preservation,
    Price,
    Ref,
    Subject,
    Waiver,
)
from .unwrapper import DoajUnwrapper

__all__ = [
    "Admin",
    "APIError",
    "Apc",
    "Article",
    "ArticleBibjson",
    "ArticleDisplay",
    "ArticleJournal",
    "ArticlesClient",
    "ArticlesSyncClient",
    "AuthError",
    "Author",
    "BibliofabricError",
    "ConfigurationError",
    "Copyright",
    "DOAJ_API_BASE_URL",
    "DOAJ_DEFAULT_PAGE_SIZE",
    "DOAJ_DIALECT",
    "DOAJ_ITERATE_PAGE_SIZE",
    "DOAJ_MAX_OFFSET",
    "DOAJ_JOURNAL_CSV_URL",
    "DOAJ_MAX_PAGE_SIZE",
    "DepositPolicy",
    "Editorial",
    "Identifier",
    "Journal",
    "JournalBibjson",
    "JournalPublisher",
    "JournalsClient",
    "JournalsSyncClient",
    "License",
    "Link",
    "NetworkError",
    "NotFoundError",
    "OtherCharges",
    "Page",
    "PidScheme",
    "Plagiarism",
    "Preservation",
    "Price",
    "RateLimitError",
    "Ref",
    "Subject",
    "DoajResourceSyncClient",
    "DoajClient",
    "DoajResourceClient",
    "DoajSettings",
    "DoajSyncClient",
    "DoajUnwrapper",
    "TimeoutError",
    "ValidationError",
    "Waiver",
    "doi_query",
    "get_settings",
    "issn_query",
    "iter_journal_csv",
    "quote_query",
]
