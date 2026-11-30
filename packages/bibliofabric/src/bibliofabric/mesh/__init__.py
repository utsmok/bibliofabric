"""bibliofabric.mesh: Python interface for the MeSH RDF API."""

from ._async.client import MeshClient
from ._async.lookup import MATCH_MODES, LookupResource
from ._async.records import RecordsResource
from ._async.sparql import SparqlResource
from ._sync.client import MeshSyncClient
from ._sync.lookup import LookupSyncResource
from ._sync.records import RecordsSyncResource
from ._sync.sparql import SparqlSyncResource
from .config import MeshSettings
from .dialect import LOOKUP_LIMIT_MAX, MESH_BASE_URL, SPARQL_LIMIT_MAX
from .ids import URI_PREFIX, normalize_mesh_id
from .models import (
    DescriptorDetails,
    DescriptorTerm,
    JsonLdText,
    LookupHit,
    MeshRecord,
    SparqlBinding,
    SparqlBindingValue,
    SparqlHead,
    SparqlResult,
    SparqlResults,
)

__all__ = [
    "DescriptorDetails",
    "DescriptorTerm",
    "JsonLdText",
    "LOOKUP_LIMIT_MAX",
    "LookupHit",
    "LookupResource",
    "LookupSyncResource",
    "MATCH_MODES",
    "MESH_BASE_URL",
    "MeshClient",
    "MeshRecord",
    "MeshSettings",
    "MeshSyncClient",
    "RecordsResource",
    "RecordsSyncResource",
    "SPARQL_LIMIT_MAX",
    "SparqlBinding",
    "SparqlBindingValue",
    "SparqlHead",
    "SparqlResult",
    "SparqlResults",
    "SparqlResource",
    "SparqlSyncResource",
    "URI_PREFIX",
    "normalize_mesh_id",
]
