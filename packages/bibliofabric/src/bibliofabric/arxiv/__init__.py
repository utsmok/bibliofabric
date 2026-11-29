"""bibliofabric.arxiv: Python interface for the arXiv API."""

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

from ._async.client import ArxivClient
from ._async.query import BATCH_SIZE, QueryClient
from ._sync.client import ArxivSyncClient
from ._sync.query import QuerySyncClient
from .atom import parse_feed
from .config import ArxivSettings, get_settings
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
from .unwrapper import ArxivUnwrapper

__all__ = [
    "ARXIV_API_BASE_URL",
    "APIError",
    "ArxivClient",
    "ArxivSettings",
    "ArxivSyncClient",
    "ArxivUnwrapper",
    "ArxivAuthor",
    "ArxivEntry",
    "ArxivLink",
    "AuthError",
    "BATCH_SIZE",
    "BibliofabricError",
    "ConfigurationError",
    "DEFAULT_PAGE_SIZE",
    "MAX_RESULTS_PER_PAGE",
    "MAX_TOTAL_RESULTS",
    "NetworkError",
    "NotFoundError",
    "Page",
    "QueryClient",
    "QuerySyncClient",
    "RateLimitError",
    "SORT_BY",
    "SORT_ORDER",
    "TimeoutError",
    "ValidationError",
    "clause",
    "combine",
    "date_range",
    "get_settings",
    "parse_feed",
]
