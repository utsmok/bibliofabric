"""bibliofabric.hal: Python interface for the HAL search and referential API."""

from . import export as _export  # registers as_record adapters
from ._async.client import HalClient
from ._async.doctypes import DocumentTypesResource
from ._async.documents import DocumentsResource, document_query
from ._async.references import (
    AuthorsResource,
    DomainsResource,
    InstancesResource,
    JournalsResource,
    MetadatasResource,
    ProjectsResource,
    RefResource,
    StructuresResource,
)
from ._sync.client import HalSyncClient
from ._sync.doctypes import DocumentTypesSyncResource
from ._sync.documents import DocumentsSyncResource
from ._sync.references import (
    AuthorsSyncResource,
    DomainsSyncResource,
    InstancesSyncResource,
    JournalsSyncResource,
    MetadatasSyncResource,
    ProjectsSyncResource,
    RefSyncResource,
    StructuresSyncResource,
)
from .config import HalSettings
from .filters import DocumentFilters
from .models import (
    Doctype,
    HalAuthor,
    HalDocument,
    HalDomain,
    HalInstance,
    HalJournal,
    HalMetadata,
    HalProject,
    HalStructure,
)

__all__ = [
    "AuthorsResource",
    "AuthorsSyncResource",
    "DocumentFilters",
    "DocumentTypesResource",
    "DocumentTypesSyncResource",
    "DocumentsResource",
    "DocumentsSyncResource",
    "DomainsResource",
    "DomainsSyncResource",
    "Doctype",
    "HalAuthor",
    "HalClient",
    "HalDocument",
    "HalDomain",
    "HalInstance",
    "HalJournal",
    "HalMetadata",
    "HalProject",
    "HalSettings",
    "HalStructure",
    "HalSyncClient",
    "InstancesResource",
    "InstancesSyncResource",
    "JournalsResource",
    "JournalsSyncResource",
    "MetadatasResource",
    "MetadatasSyncResource",
    "ProjectsResource",
    "ProjectsSyncResource",
    "RefResource",
    "RefSyncResource",
    "StructuresResource",
    "StructuresSyncResource",
    "document_query",
]
