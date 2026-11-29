"""bibliofabric.opencitations: Python interface for the OpenCitations Index and Meta APIs."""

from ._async.client import OpenCitationsClient
from ._async.resources import IndexResource, MetaResource
from ._sync.client import OpenCitationsSyncClient
from ._sync.resources import IndexSyncResource, MetaSyncResource
from .config import OpenCitationsSettings
from .csvparse import parse_csv_rows
from .ids import (
    ParsedIdentifier,
    normalize_index_id,
    normalize_issn,
    normalize_meta_ids,
    normalize_oci,
    normalize_person_id,
    parse_identifiers,
)
from .models import (
    Citation,
    Count,
    MetadataRecord,
    SparqlBinding,
    SparqlHead,
    SparqlResult,
    SparqlResults,
    SparqlTerm,
)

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
    "SparqlHead",
    "SparqlResult",
    "SparqlResults",
    "SparqlTerm",
    "normalize_index_id",
    "normalize_issn",
    "normalize_meta_ids",
    "normalize_oci",
    "normalize_person_id",
    "parse_csv_rows",
    "parse_identifiers",
]
