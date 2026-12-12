"""bibliofabric.base: Python interface for the BASE HTTP interface."""

from . import export as _export  # registers as_record adapters
from ._async.client import BaseClient
from ._async.documents import DocumentsResource
from ._async.repositories import RepositoriesResource
from ._async.resources import BaseResource
from ._sync.client import BaseSyncClient
from ._sync.documents import DocumentsSyncResource
from ._sync.repositories import RepositoriesSyncResource
from ._sync.resources import BaseSyncResource
from .config import BaseSettings
from .dialect import BASE_DIALECT, FACET_FIELDS, SORT_FIELDS
from .models import Document, Repository, RepositoryProfile

__all__ = [
    "BASE_DIALECT",
    "BaseClient",
    "BaseResource",
    "BaseSettings",
    "BaseSyncClient",
    "BaseSyncResource",
    "Document",
    "DocumentsResource",
    "DocumentsSyncResource",
    "FACET_FIELDS",
    "Repository",
    "RepositoriesResource",
    "RepositoriesSyncResource",
    "RepositoryProfile",
    "SORT_FIELDS",
]
