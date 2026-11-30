"""bibliofabric.viaf: Python interface for the VIAF API."""

from bibliofabric.ids import normalize_viaf

from ._async.client import ViafClient
from ._async.clusters import BriefClustersResource, ClustersResource
from ._async.suggest import SuggestResource
from ._sync.client import ViafSyncClient
from ._sync.clusters import BriefClustersSyncResource, ClustersSyncResource
from ._sync.suggest import SuggestSyncResource
from .cluster import parse_cluster
from .config import ViafSettings
from .dialect import CQL_RELATIONS, VIAF_API_BASE_URL, cql
from .models import (
    ViafBriefCluster,
    ViafCluster,
    ViafData,
    ViafDatafield,
    ViafExplain,
    ViafFixed,
    ViafHistoryEntry,
    ViafMainHeadingElement,
    ViafMainHeadings,
    ViafSource,
    ViafSourceRef,
    ViafSubfield,
    ViafSuggestion,
    ViafTitles,
    ViafVariant,
    ViafWork,
    ViafXLink,
)
from .sru import parse_explain, parse_search_response

__all__ = [
    "BriefClustersResource",
    "BriefClustersSyncResource",
    "ClustersResource",
    "ClustersSyncResource",
    "CQL_RELATIONS",
    "SuggestResource",
    "SuggestSyncResource",
    "VIAF_API_BASE_URL",
    "ViafBriefCluster",
    "ViafClient",
    "ViafCluster",
    "ViafData",
    "ViafDatafield",
    "ViafExplain",
    "ViafFixed",
    "ViafHistoryEntry",
    "ViafMainHeadings",
    "ViafMainHeadingElement",
    "ViafSettings",
    "ViafSource",
    "ViafSourceRef",
    "ViafSubfield",
    "ViafSuggestion",
    "ViafSyncClient",
    "ViafTitles",
    "ViafVariant",
    "ViafWork",
    "ViafXLink",
    "cql",
    "normalize_viaf",
    "parse_cluster",
    "parse_explain",
    "parse_search_response",
]
