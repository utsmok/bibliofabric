"""bibliofabric.re3data: Python interface for the re3data API (schema 4.0)."""

from ._async.client import Re3dataClient
from ._async.resources import RepositoriesResource, RepositoryResource
from ._sync.client import Re3dataSyncClient
from ._sync.resources import RepositoriesSyncResource, RepositorySyncResource
from .config import Re3dataSettings
from .dialect import RE3DATA_API_BASE_URL, RE3DATA_DIALECT
from .filters import Re3dataFilters
from .models import (
    Api,
    ContentType,
    DataAccess,
    DatabaseAccess,
    DataUpload,
    FunderIdentifier,
    FundingInformation,
    Institution,
    InstitutionIdentifier,
    License,
    Link,
    LocalizedName,
    MetadataStandard,
    Policy,
    Repository,
    RepositoryContact,
    RepositoryIdentifier,
    RepositoryIdentifiers,
    RepositorySummary,
    Subject,
    Syndication,
)
from .record import parse_repository, parse_repository_list

__all__ = [
    "RE3DATA_API_BASE_URL",
    "RE3DATA_DIALECT",
    "Api",
    "ContentType",
    "DataAccess",
    "DatabaseAccess",
    "DataUpload",
    "FunderIdentifier",
    "FundingInformation",
    "Institution",
    "InstitutionIdentifier",
    "License",
    "Link",
    "LocalizedName",
    "MetadataStandard",
    "Policy",
    "Re3dataClient",
    "Re3dataFilters",
    "Re3dataSettings",
    "Re3dataSyncClient",
    "RepositoriesResource",
    "RepositoriesSyncResource",
    "Repository",
    "RepositoryContact",
    "RepositoryIdentifier",
    "RepositoryIdentifiers",
    "RepositoryResource",
    "RepositorySummary",
    "RepositorySyncResource",
    "Subject",
    "Syndication",
    "parse_repository",
    "parse_repository_list",
]
