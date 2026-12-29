"""bibliofabric.pangaea: Python interface for PANGAEA, the Data Publisher
for Earth and Environmental Science (DOI landing, search index, OAI-PMH)."""

from ._async.client import PangaeaClient
from ._async.resources.datasets import DatasetsResource
from ._async.resources.metadata import MetadataResource
from ._sync.client import PangaeaSyncClient
from ._sync.resources.datasets import DatasetsSyncResource
from ._sync.resources.metadata import MetadataSyncResource
from .config import PangaeaSettings
from .dialect import CitationFormat
from .ids import PANGAEA_DOI_PREFIX, oai_identifier, pangaea_doi, pangaea_number
from .models import (
    PangaeaAgent,
    PangaeaCreativeWork,
    PangaeaDataset,
    PangaeaDefinedTerm,
    PangaeaDefinedTermSet,
    PangaeaDistribution,
    PangaeaFunding,
    PangaeaGeo,
    PangaeaPlace,
    PangaeaSearchHit,
    PangaeaSize,
    PangaeaVariable,
    downloadable_renditions,
)

__all__ = [
    "CitationFormat",
    "DatasetsResource",
    "DatasetsSyncResource",
    "downloadable_renditions",
    "MetadataResource",
    "MetadataSyncResource",
    "oai_identifier",
    "PANGAEA_DOI_PREFIX",
    "pangaea_doi",
    "PangaeaAgent",
    "PangaeaClient",
    "PangaeaCreativeWork",
    "PangaeaDataset",
    "PangaeaDefinedTerm",
    "PangaeaDefinedTermSet",
    "PangaeaDistribution",
    "PangaeaFunding",
    "PangaeaGeo",
    "pangaea_number",
    "PangaeaPlace",
    "PangaeaSearchHit",
    "PangaeaSettings",
    "PangaeaSize",
    "PangaeaSyncClient",
    "PangaeaVariable",
]
