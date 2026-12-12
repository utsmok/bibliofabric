"""bibliofabric.yiigle: Python interface for the Yiigle medical journal platform."""

from . import export as _export  # registers as_record adapters
from ._async.client import YiigleClient
from ._async.works import WorksResource, YiigleFacets
from ._sync.client import YiigleSyncClient
from ._sync.works import SyncYiigleFacets, WorksSyncResource
from .config import YiigleSettings
from .models import YiigleArticle, article_url
from .terms import search_terms

__all__ = [
    "SyncYiigleFacets",
    "WorksResource",
    "WorksSyncResource",
    "YiigleArticle",
    "YiigleClient",
    "YiigleFacets",
    "YiigleSettings",
    "YiigleSyncClient",
    "article_url",
    "search_terms",
]
