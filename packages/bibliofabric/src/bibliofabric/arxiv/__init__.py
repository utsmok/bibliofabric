"""bibliofabric.arxiv: Python interface for the arXiv API."""

from ._async.client import ArxivClient
from ._async.query import BATCH_SIZE, QueryResource
from ._sync.client import ArxivSyncClient
from ._sync.query import QuerySyncResource
from .atom import parse_feed
from .config import ArxivSettings
from .dialect import (
    ARXIV_API_BASE_URL,
    DEFAULT_PAGE_SIZE,
    MAX_RESULTS_PER_PAGE,
    MAX_TOTAL_RESULTS,
    SORT_BY,
    SORT_ORDER,
)
from .models import ArxivAuthor, ArxivEntry, ArxivLink
from .queries import clause, combine, date_range

__all__ = [
    "ARXIV_API_BASE_URL",
    "ArxivClient",
    "ArxivSettings",
    "ArxivSyncClient",
    "ArxivAuthor",
    "ArxivEntry",
    "ArxivLink",
    "BATCH_SIZE",
    "DEFAULT_PAGE_SIZE",
    "MAX_RESULTS_PER_PAGE",
    "MAX_TOTAL_RESULTS",
    "QueryResource",
    "QuerySyncResource",
    "SORT_BY",
    "SORT_ORDER",
    "clause",
    "combine",
    "date_range",
    "parse_feed",
]
