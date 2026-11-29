"""bibliofabric.doaj: Python interface for the DOAJ API v4."""

from ._async.articles import ArticlesResource
from ._async.base import quote_query
from ._async.client import DoajClient
from ._async.journals import JournalsResource
from ._sync.articles import ArticlesSyncResource
from ._sync.client import DoajSyncClient
from ._sync.journals import JournalsSyncResource
from .config import DoajSettings
from .dialect import (
    DOAJ_API_BASE_URL,
    DOAJ_DEFAULT_PAGE_SIZE,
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

__all__ = [
    "Admin",
    "Apc",
    "Article",
    "ArticleBibjson",
    "ArticleDisplay",
    "ArticleJournal",
    "ArticlesResource",
    "ArticlesSyncResource",
    "Author",
    "Copyright",
    "DOAJ_API_BASE_URL",
    "DOAJ_DEFAULT_PAGE_SIZE",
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
    "JournalsResource",
    "JournalsSyncResource",
    "License",
    "Link",
    "OtherCharges",
    "PidScheme",
    "Plagiarism",
    "Preservation",
    "Price",
    "Ref",
    "Subject",
    "DoajClient",
    "DoajSettings",
    "DoajSyncClient",
    "Waiver",
    "doi_query",
    "issn_query",
    "iter_journal_csv",
    "quote_query",
]
