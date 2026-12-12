"""bibliofabric.rxiv: Python interface for the bioRxiv and medRxiv API."""

from . import export as _export  # registers as_record adapters
from ._async.client import RxivClient
from ._async.routes import (
    DetailsResource,
    FundersResource,
    PublishedResource,
    StatisticsResource,
)
from ._sync.client import RxivSyncClient
from ._sync.routes import (
    DetailsSyncResource,
    FundersSyncResource,
    PublishedSyncResource,
    StatisticsSyncResource,
)
from .config import RxivSettings
from .dialect import (
    BIORXIV_API_BASE_URL,
    DETAILS_PAGE_SIZE,
    PUBLISHED_PAGE_SIZE,
    SERVERS,
    STATISTICS_INTERVALS,
    date_range,
    server_segment,
)
from .models import (
    ContentStatistic,
    FunderDeclaration,
    Preprint,
    PublishedArticle,
    UsageStatistic,
)

__all__ = [
    "BIORXIV_API_BASE_URL",
    "ContentStatistic",
    "DETAILS_PAGE_SIZE",
    "DetailsResource",
    "DetailsSyncResource",
    "FunderDeclaration",
    "FundersResource",
    "FundersSyncResource",
    "PUBLISHED_PAGE_SIZE",
    "Preprint",
    "RxivClient",
    "RxivSettings",
    "RxivSyncClient",
    "PublishedArticle",
    "PublishedResource",
    "PublishedSyncResource",
    "SERVERS",
    "STATISTICS_INTERVALS",
    "StatisticsResource",
    "StatisticsSyncResource",
    "UsageStatistic",
    "date_range",
    "server_segment",
]
