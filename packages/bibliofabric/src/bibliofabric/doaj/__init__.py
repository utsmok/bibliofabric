"""bibliofabric.doaj: Python interface for the DOAJ API v4."""

from ._async.articles import ArticlesResource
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
from .journal_csv import JournalCsvRow, iter_journal_csv, iter_journal_csv_rows
from .models import Article, Journal

__all__ = [
    "Article",
    "ArticlesResource",
    "ArticlesSyncResource",
    "DoajClient",
    "DoajSettings",
    "DoajSyncClient",
    "DOAJ_API_BASE_URL",
    "DOAJ_DEFAULT_PAGE_SIZE",
    "DOAJ_ITERATE_PAGE_SIZE",
    "DOAJ_MAX_OFFSET",
    "DOAJ_JOURNAL_CSV_URL",
    "DOAJ_MAX_PAGE_SIZE",
    "Journal",
    "JournalCsvRow",
    "JournalsResource",
    "JournalsSyncResource",
    "doi_query",
    "issn_query",
    "iter_journal_csv",
    "iter_journal_csv_rows",
]
