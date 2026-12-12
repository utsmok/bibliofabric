"""bibliofabric.nssd: Python interface for the National Social Sciences Database."""

from . import export as _export  # registers as_record adapters
from ._async.client import NssdClient
from ._async.works import WorksResource
from ._sync.client import NssdSyncClient
from ._sync.works import WorksSyncResource
from .config import NssdSettings
from .expression import is_expression, search_expression
from .models import NssdArticle, article_url

__all__ = [
    "NssdArticle",
    "NssdClient",
    "NssdSettings",
    "NssdSyncClient",
    "WorksResource",
    "WorksSyncResource",
    "article_url",
    "is_expression",
    "search_expression",
]
