"""bibliofabric.thoth: Python client for the Thoth Open Metadata GraphQL API."""

from ._async.client import ThothClient
from ._async.resources import BooksResource, PublishersResource, WorksResource
from ._sync.client import ThothSyncClient
from ._sync.resources import (
    BooksSyncResource,
    PublishersSyncResource,
    WorksSyncResource,
)
from .config import ThothSettings
from .dialect import THOTH_API_BASE_URL, THOTH_GRAPHQL_PATH
from .models import (
    ThothContribution,
    ThothImprint,
    ThothPublication,
    ThothPublisher,
    ThothWork,
)

__all__ = [
    "BooksResource",
    "BooksSyncResource",
    "PublishersResource",
    "PublishersSyncResource",
    "THOTH_API_BASE_URL",
    "THOTH_GRAPHQL_PATH",
    "ThothClient",
    "ThothContribution",
    "ThothImprint",
    "ThothPublication",
    "ThothPublisher",
    "ThothSettings",
    "ThothSyncClient",
    "ThothWork",
    "WorksResource",
    "WorksSyncResource",
]
