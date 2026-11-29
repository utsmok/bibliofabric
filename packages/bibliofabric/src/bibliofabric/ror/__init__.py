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
    AffiliationMatch,
    Organization,
    RorDump,
)

__all__ = [
    "AffiliationMatch",
    "compact_external_id",
    "DumpsResource",
    "DumpsSyncResource",
    "external_id_query",
    "FUNDREF_DOI_PREFIX",
    "fundref_doi_from_id",
    "fundref_id_from_doi",
    "index_external_ids",
    "iter_dump_records",
    "Organization",
    "OrganizationsResource",
    "OrganizationsSyncResource",
    "OrganizationFilters",
    "RorDump",
    "RorClient",
    "RorSettings",
    "RorSyncClient",
]
