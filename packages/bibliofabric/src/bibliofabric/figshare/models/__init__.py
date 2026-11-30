"""Pydantic models for Figshare articles, collections, projects, and vocabularies."""

from .article import (
    FigshareArticle,
    FigshareArticleVersionRef,
    FigshareAuthor,
    FigshareConfidentiality,
    FigshareCustomField,
    FigshareEmbargo,
    FigshareFile,
    FigshareFunding,
    FigshareRelatedMaterial,
    FigshareTimeline,
)
from .collection import (
    FigshareCollaborator,
    FigshareCollection,
    FigshareCollectionVersionRef,
    FigshareProject,
)
from .vocabulary import (
    FigshareAltmetricInstitution,
    FigshareCategory,
    FigshareItemType,
    FigshareLicense,
)

__all__ = [
    "FigshareAltmetricInstitution",
    "FigshareArticle",
    "FigshareArticleVersionRef",
    "FigshareAuthor",
    "FigshareCategory",
    "FigshareCollection",
    "FigshareCollectionVersionRef",
    "FigshareCollaborator",
    "FigshareConfidentiality",
    "FigshareCustomField",
    "FigshareEmbargo",
    "FigshareFile",
    "FigshareItemType",
    "FigshareLicense",
    "FigshareProject",
    "FigshareRelatedMaterial",
    "FigshareTimeline",
]
