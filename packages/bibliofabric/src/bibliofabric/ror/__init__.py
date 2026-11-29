"""bibliofabric.ror: Python interface for the ROR API v2."""

from ._async.client import RorClient
from ._async.dumps import DumpsResource
from ._async.organizations import OrganizationsResource
from ._sync.client import RorSyncClient
from ._sync.dumps import DumpsSyncResource
from ._sync.organizations import OrganizationsSyncResource
from .config import RorSettings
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
    "compact_external_id",
    "DumpsResource",
    "DumpsSyncResource",
    "DumpFile",
    "DumpFileLinks",
    "DumpLinks",
    "DumpMetadata",
    "external_id_query",
    "ExternalId",
    "FUNDREF_DOI_PREFIX",
    "fundref_doi_from_id",
    "fundref_id_from_doi",
    "GeonamesDetails",
    "index_external_ids",
    "iter_dump_records",
    "Link",
    "Location",
    "Name",
    "Organization",
    "OrganizationsResource",
    "OrganizationsSyncResource",
    "OrganizationFilters",
    "Relationship",
    "RorDump",
    "RorClient",
    "RorSettings",
    "RorSyncClient",
]
