"""Pydantic models for Identifiers.org records."""

from .registry import Deprecation, Institution, Location, Namespace, RegistryResource
from .resolver import (
    NamespaceUsage,
    Recommendation,
    Resolution,
    ResolutionPayload,
    ResolvedResource,
    ReverseMatch,
    ReverseMatches,
)

__all__ = [
    "Deprecation",
    "Institution",
    "Location",
    "Namespace",
    "NamespaceUsage",
    "Recommendation",
    "RegistryResource",
    "Resolution",
    "ResolutionPayload",
    "ResolvedResource",
    "ReverseMatch",
    "ReverseMatches",
]
