"""Typed Python client for the NCBI PubTator 3 text-mining API."""

from . import export as _export  # registers as_record adapters
from ._async.client import PubtatorClient
from ._async.documents import DocumentsResource
from ._async.entities import EntitiesResource
from ._async.export import ExportResource
from ._async.relations import RelationsResource
from ._sync.client import PubtatorSyncClient
from ._sync.documents import DocumentsSyncResource
from ._sync.entities import EntitiesSyncResource
from ._sync.export import ExportSyncResource
from ._sync.relations import RelationsSyncResource
from .config import PubtatorSettings
from .models import (
    BiocAnnotation,
    BiocDocument,
    BiocEntity,
    BiocExport,
    BiocLocation,
    BiocPassage,
    BiocRelation,
    BiocRelationDisplay,
    BiocRelationInfons,
    EntityMatch,
    EntityRelation,
    SearchCitations,
    SearchDocument,
)

__all__ = [
    "BiocAnnotation",
    "BiocDocument",
    "BiocEntity",
    "BiocExport",
    "BiocLocation",
    "BiocPassage",
    "BiocRelation",
    "BiocRelationDisplay",
    "BiocRelationInfons",
    "DocumentsResource",
    "DocumentsSyncResource",
    "EntitiesResource",
    "EntitiesSyncResource",
    "EntityMatch",
    "EntityRelation",
    "ExportResource",
    "ExportSyncResource",
    "PubtatorClient",
    "PubtatorSettings",
    "PubtatorSyncClient",
    "RelationsResource",
    "RelationsSyncResource",
    "SearchCitations",
    "SearchDocument",
]
