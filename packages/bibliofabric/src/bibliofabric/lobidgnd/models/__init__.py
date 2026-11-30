"""Models for the lobid-gnd client."""

from .gnd import (
    Depiction,
    DescribedBy,
    Geometry,
    GndResource,
    GndSuggestion,
    IdLabel,
    SameAsCollection,
    SameAsEntry,
)
from .reconcile import (
    ReconcileCandidate,
    ReconcileManifest,
    ReconcileQuery,
    ReconcileQueryResult,
    ReconcileResponse,
    ReconcileType,
)

__all__ = [
    "Depiction",
    "DescribedBy",
    "GndResource",
    "GndSuggestion",
    "Geometry",
    "IdLabel",
    "ReconcileCandidate",
    "ReconcileManifest",
    "ReconcileQuery",
    "ReconcileQueryResult",
    "ReconcileResponse",
    "ReconcileType",
    "SameAsCollection",
    "SameAsEntry",
]
