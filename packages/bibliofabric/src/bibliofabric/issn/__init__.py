"""bibliofabric.issn: Python interface for the ISSN Portal."""

from ._async.client import IssnClient
from ._async.ltwa import LtwaResource
from ._async.resources import IssnLResource, RecordsResource
from ._async.search import SearchResource
from ._sync.client import IssnSyncClient
from ._sync.ltwa import LtwaSyncResource
from ._sync.resources import IssnLSyncResource, RecordsSyncResource
from ._sync.search import SearchSyncResource
from .config import IssnSettings
from .dialect import ISSN_L_TABLE_URL
from .filters import is_valid_issn, require_issn
from .issn_l_table import IssnLink, iter_issn_l_clusters, iter_issn_to_issn_l
from .ltwa_parser import parse_ltwa_page
from .models import (
    GenerationActivity,
    HasPart,
    IdentifiedBy,
    IsPartOf,
    IssnLRecord,
    IssnRecord,
    LangString,
    LtwaEntry,
    LtwaPage,
    OtherMedium,
    RecordAttribution,
    RecordProvenance,
    SearchHit,
    SearchPage,
    TitleValue,
)
from .parser import parse_issn_l, parse_issn_record, record_issn
from .search_parser import parse_search_page

__all__ = [
    "GenerationActivity",
    "HasPart",
    "IdentifiedBy",
    "IsPartOf",
    "IssnLResource",
    "IssnLRecord",
    "IssnLSyncResource",
    "IssnLink",
    "ISSN_L_TABLE_URL",
    "iter_issn_l_clusters",
    "iter_issn_to_issn_l",
    "is_valid_issn",
    "LangString",
    "LtwaResource",
    "LtwaEntry",
    "LtwaPage",
    "LtwaSyncResource",
    "OtherMedium",
    "parse_issn_l",
    "parse_issn_record",
    "parse_ltwa_page",
    "parse_search_page",
    "RecordAttribution",
    "RecordProvenance",
    "RecordsResource",
    "RecordsSyncResource",
    "record_issn",
    "require_issn",
    "SearchResource",
    "SearchHit",
    "SearchPage",
    "SearchSyncResource",
    "TitleValue",
    "IssnClient",
    "IssnRecord",
    "IssnSettings",
    "IssnSyncClient",
]
