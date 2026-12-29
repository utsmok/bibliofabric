"""bibliofabric.pmc: Python interface for the PMC ID Converter and the PMC
Open Access Subset Open Data bucket."""

from ._async.client import PmcClient
from ._async.resources.articles import ArticlesResource
from ._async.resources.opendata import OpenDataResource
from ._sync.client import PmcSyncClient
from ._sync.resources.articles import ArticlesSyncResource
from ._sync.resources.opendata import OpenDataSyncResource
from .config import PmcSettings
from .dialect import IDCONV_MAX_IDS
from .ids import IdType, detect_id_type, normalize_id, pmcid_number
from .models import ArticleIds, ArticleManifest, ArticleVersion, ObjectInfo
from .s3 import split_object_source

__all__ = [
    "ArticleIds",
    "ArticleManifest",
    "ArticlesResource",
    "ArticlesSyncResource",
    "ArticleVersion",
    "detect_id_type",
    "IDCONV_MAX_IDS",
    "IdType",
    "normalize_id",
    "ObjectInfo",
    "OpenDataResource",
    "OpenDataSyncResource",
    "pmcid_number",
    "PmcClient",
    "PmcSettings",
    "PmcSyncClient",
    "split_object_source",
]
