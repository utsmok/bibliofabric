"""bibliofabric.arxiv: Python interface for the arXiv API."""

from . import export as _export  # registers as_record adapters
from ._async.client import ArxivClient
from ._async.query import QueryResource
from ._sync.client import ArxivSyncClient
from ._sync.query import QuerySyncResource
from .atom import parse_feed
from .config import ArxivSettings
from .dialect import (
    ARXIV_API_BASE_URL,
    ARXIV_BATCH_SIZE,
    ARXIV_DEFAULT_PAGE_SIZE,
    ARXIV_ITERATE_PAGE_SIZE,
    ARXIV_MAX_RESULTS_PER_PAGE,
    ARXIV_MAX_TOTAL_RESULTS,
)
from .models import ArxivAuthor, ArxivEntry, ArxivLink
from .queries import clause, combine, date_range

__all__ = [
    "ARXIV_API_BASE_URL",
    "ARXIV_BATCH_SIZE",
    "ARXIV_DEFAULT_PAGE_SIZE",
    "ARXIV_ITERATE_PAGE_SIZE",
    "ARXIV_MAX_RESULTS_PER_PAGE",
    "ARXIV_MAX_TOTAL_RESULTS",
    "ArxivClient",
    "ArxivSettings",
    "ArxivSyncClient",
    "ArxivAuthor",
    "ArxivEntry",
    "ArxivLink",
    "QueryResource",
    "QuerySyncResource",
    "clause",
    "combine",
    "date_range",
    "parse_feed",
]
