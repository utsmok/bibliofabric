"""bibliofabric.doi: Python interface for the DOI System proxy at doi.org."""

from . import export as _export  # registers as_record adapters
from ._async.client import DoiClient
from ._sync.client import DoiSyncClient
from .config import DoiSettings
from .dialect import normalize_doi, strip_doi_form
from .media_types import (
    AGENCY_SUPPORT,
    BIBLIOGRAPHY,
    BIBTEX,
    CSL_JSON,
    DATACITE_JSON,
    DATACITE_XML,
    JSON_MEDIA_TYPES,
    MEDIA_TYPES,
    ONIX_DOI_XML,
    RDF_XML,
    RIS,
    SCHEMAORG_JSONLD,
    TURTLE,
    UNIXREF_XML,
    UNIXSD_XML,
)
from .models import (
    AgencyAnswer,
    CslItem,
    DataciteRecord,
    HandleAdminValue,
    HandleRecord,
    HandleValue,
    HandleValueData,
    RedirectLocation,
    SchemaOrgThing,
)

__all__ = [
    "AGENCY_SUPPORT",
    "AgencyAnswer",
    "BIBLIOGRAPHY",
    "BIBTEX",
    "CSL_JSON",
    "CslItem",
    "DATACITE_JSON",
    "DATACITE_XML",
    "DataciteRecord",
    "HandleAdminValue",
    "HandleRecord",
    "HandleValue",
    "HandleValueData",
    "DoiClient",
    "DoiSettings",
    "DoiSyncClient",
    "JSON_MEDIA_TYPES",
    "MEDIA_TYPES",
    "ONIX_DOI_XML",
    "RDF_XML",
    "RIS",
    "RedirectLocation",
    "SCHEMAORG_JSONLD",
    "SchemaOrgThing",
    "TURTLE",
    "UNIXREF_XML",
    "UNIXSD_XML",
    "normalize_doi",
    "strip_doi_form",
]
