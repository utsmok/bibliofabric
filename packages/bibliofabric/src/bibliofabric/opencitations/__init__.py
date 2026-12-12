"""bibliofabric.opencitations: Python interface for the OpenCitations Index and Meta APIs."""

from bibliofabric.sparql import (
    SparqlBinding,
    SparqlBindingValue,
    SparqlHead,
    SparqlResult,
    SparqlResults,
)

from . import export as _export  # registers as_record adapters
from ._async.client import OpenCitationsClient
from ._async.resources import IndexResource, MetaResource
from ._sync.client import OpenCitationsSyncClient
from ._sync.resources import IndexSyncResource, MetaSyncResource
from .config import OpenCitationsSettings
from .ids import (
    ParsedIdentifier,
    meta_id_chunks,
    meta_id_parts,
    normalize_index_id,
    normalize_issn,
    normalize_meta_ids,
    normalize_oci,
    normalize_person_id,
    parse_identifiers,
)
from .models import Citation, Count, MetadataRecord

__all__ = [
    "Citation",
    "Count",
    "IndexResource",
    "IndexSyncResource",
    "MetaResource",
    "MetadataRecord",
    "MetaSyncResource",
    "OpenCitationsClient",
    "OpenCitationsSettings",
    "OpenCitationsSyncClient",
    "ParsedIdentifier",
    "SparqlBinding",
    "SparqlBindingValue",
    "SparqlHead",
    "SparqlResult",
    "SparqlResults",
    "meta_id_chunks",
    "meta_id_parts",
    "normalize_index_id",
    "normalize_issn",
    "normalize_meta_ids",
    "normalize_oci",
    "normalize_person_id",
    "parse_identifiers",
]
