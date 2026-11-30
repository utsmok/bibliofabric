"""bibliofabric.lobidgnd: Python interface for the lobid-gnd API."""

from ._async.authorities import AuthoritiesResource
from ._async.client import LobidGndClient
from ._async.reconcile import ReconcileResource
from ._sync.authorities import AuthoritiesSyncResource
from ._sync.client import LobidGndSyncClient
from ._sync.reconcile import ReconcileSyncResource
from .config import LobidGndSettings
from .dialect import (
    GND_ENTITY_TYPES,
    LOBIDGND_API_BASE_URL,
    LOBIDGND_CONTEXT_URL,
    LOBIDGND_DIALECT,
)
from .filters import GndFilter
from .jsonl import iter_gnd_jsonl
from .models import (
    Depiction,
    DescribedBy,
    Geometry,
    GndResource,
    GndSuggestion,
    IdLabel,
    ReconcileCandidate,
    ReconcileManifest,
    ReconcileQuery,
    ReconcileQueryResult,
    ReconcileResponse,
    ReconcileType,
    SameAsCollection,
    SameAsEntry,
)

__all__ = [
    "Depiction",
    "DescribedBy",
    "GND_ENTITY_TYPES",
    "GndFilter",
    "GndResource",
    "GndSuggestion",
    "Geometry",
    "IdLabel",
    "LOBIDGND_API_BASE_URL",
    "LOBIDGND_CONTEXT_URL",
    "LOBIDGND_DIALECT",
    "LobidGndClient",
    "LobidGndSettings",
    "LobidGndSyncClient",
    "AuthoritiesResource",
    "AuthoritiesSyncResource",
    "ReconcileCandidate",
    "ReconcileManifest",
    "ReconcileQuery",
    "ReconcileQueryResult",
    "ReconcileResource",
    "ReconcileResponse",
    "ReconcileSyncResource",
    "ReconcileType",
    "SameAsCollection",
    "SameAsEntry",
    "iter_gnd_jsonl",
]
