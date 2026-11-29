"""bibliofabric.ror: Python interface for the ROR API v2."""

from bibliofabric import Page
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

from ._async.client import RorClient
from ._async.dialect import serialize_filter_params
from ._async.dumps import DumpsClient
from ._async.organizations import OrganizationsClient
from ._sync.client import RorSyncClient
from ._sync.dumps import DumpsSyncClient
from ._sync.organizations import OrganizationsSyncClient
from .config import RorSettings, get_settings
from .crosswalk import FUNDREF_DOI_PREFIX, fundref_doi_from_id, fundref_id_from_doi
from .dump import compact_external_id, index_external_ids, iter_dump_records
from .filters import OrganizationFilters, external_id_query
from .models import (
    Admin,
    AdminDate,
    AffiliationMatch,
    DumpFile,
    DumpFileLinks,
    DumpLinks,
    DumpMetadata,
    ExternalId,
    GeonamesDetails,
    Link,
    Location,
    Name,
    Organization,
    Relationship,
    RorDump,
)

__all__ = [
    "Admin",
    "AdminDate",
    "AffiliationMatch",
    "APIError",
    "AuthError",
    "BibliofabricError",
    "compact_external_id",
    "ConfigurationError",
    "DumpsClient",
    "DumpsSyncClient",
    "DumpFile",
    "DumpFileLinks",
    "DumpLinks",
    "DumpMetadata",
    "external_id_query",
    "ExternalId",
    "FUNDREF_DOI_PREFIX",
    "fundref_doi_from_id",
    "fundref_id_from_doi",
    "get_settings",
    "GeonamesDetails",
    "index_external_ids",
    "iter_dump_records",
    "Link",
    "Location",
    "Name",
    "NetworkError",
    "NotFoundError",
    "Organization",
    "OrganizationsClient",
    "OrganizationsSyncClient",
    "OrganizationFilters",
    "Page",
    "RateLimitError",
    "Relationship",
    "RorDump",
    "serialize_filter_params",
    "RorClient",
    "RorSettings",
    "RorSyncClient",
    "TimeoutError",
    "ValidationError",
]
