"""bibliofabric.opencitations: Python interface for the OpenCitations Index and Meta APIs."""

from bibliofabric.exceptions import (
    APIError,
    AuthError,
    BibliofabricError,
    ConfigurationError,
    NetworkError,
    NotFoundError,
    RateLimitError,
    TimeoutError,
    ValidationError,
)

from ._async.client import OpenCitationsClient
from ._async.resources import IndexClient, MetaClient
from ._sync.client import OpenCitationsSyncClient
from ._sync.resources import IndexSyncClient, MetaSyncClient
from .config import OpenCitationsSettings, get_settings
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
    "APIError",
    "AuthError",
    "BibliofabricError",
    "Citation",
    "ConfigurationError",
    "Count",
    "IndexClient",
    "IndexSyncClient",
    "MetaClient",
    "MetadataRecord",
    "MetaSyncClient",
    "NetworkError",
    "NotFoundError",
    "OpenCitationsClient",
    "OpenCitationsSettings",
    "OpenCitationsSyncClient",
    "ParsedIdentifier",
    "RateLimitError",
    "SparqlBinding",
    "SparqlHead",
    "SparqlResult",
    "SparqlResults",
    "SparqlTerm",
    "TimeoutError",
    "ValidationError",
    "get_settings",
    "normalize_index_id",
    "normalize_issn",
    "normalize_meta_ids",
    "normalize_oci",
    "normalize_person_id",
    "parse_csv_rows",
    "parse_identifiers",
]
