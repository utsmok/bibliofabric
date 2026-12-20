"""Pydantic models for Zenodo records, files, communities, and vocabularies.

The OAI-PMH models live in :mod:`bibliofabric.oai`.
"""

from .community import (
    ZenodoCommunity,
    ZenodoCommunityMetadata,
    ZenodoCommunityOrganization,
    ZenodoCommunityType,
    ZenodoDeletionStatus,
)
from .deposition import ZenodoDeposition, ZenodoDepositionFile
from .record import (
    ZenodoCommunityRef,
    ZenodoContributor,
    ZenodoCreator,
    ZenodoDate,
    ZenodoFile,
    ZenodoFileEntry,
    ZenodoFiles,
    ZenodoLicense,
    ZenodoOwner,
    ZenodoRecord,
    ZenodoRecordMetadata,
    ZenodoRelatedIdentifier,
    ZenodoRelations,
    ZenodoResourceType,
    ZenodoStats,
    ZenodoVersionInfo,
    ZenodoVersionParent,
)
from .vocabulary import ZenodoVocabulary

__all__ = [
    "ZenodoCommunity",
    "ZenodoCommunityMetadata",
    "ZenodoCommunityOrganization",
    "ZenodoCommunityRef",
    "ZenodoCommunityType",
    "ZenodoContributor",
    "ZenodoCreator",
    "ZenodoDate",
    "ZenodoDeletionStatus",
    "ZenodoDeposition",
    "ZenodoDepositionFile",
    "ZenodoFile",
    "ZenodoFileEntry",
    "ZenodoFiles",
    "ZenodoLicense",
    "ZenodoOwner",
    "ZenodoRecord",
    "ZenodoRecordMetadata",
    "ZenodoRelatedIdentifier",
    "ZenodoRelations",
    "ZenodoResourceType",
    "ZenodoStats",
    "ZenodoVocabulary",
    "ZenodoVersionInfo",
    "ZenodoVersionParent",
]
