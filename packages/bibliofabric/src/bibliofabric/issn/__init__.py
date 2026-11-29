"""bibliofabric.issn: Python interface for the ISSN Portal."""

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

from ._async.client import IssnClient
from ._async.ltwa import LtwaClient
from ._async.resources import IssnLClient, RecordsClient
from ._async.search import SearchClient
from ._sync.client import IssnSyncClient
from ._sync.ltwa import LtwaSyncClient
from ._sync.resources import IssnLSyncClient, RecordsSyncClient
from ._sync.search import SearchSyncClient
from .config import IssnSettings, get_settings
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
from .unwrapper import IssnUnwrapper

__all__ = [
    "APIError",
    "AuthError",
    "BibliofabricError",
    "ConfigurationError",
    "GenerationActivity",
    "HasPart",
    "IdentifiedBy",
    "IsPartOf",
    "IssnLClient",
    "IssnLRecord",
    "IssnLSyncClient",
    "IssnLink",
    "ISSN_L_TABLE_URL",
    "iter_issn_l_clusters",
    "iter_issn_to_issn_l",
    "is_valid_issn",
    "LangString",
    "LtwaClient",
    "LtwaEntry",
    "LtwaPage",
    "LtwaSyncClient",
    "NetworkError",
    "NotFoundError",
    "OtherMedium",
    "Page",
    "parse_issn_l",
    "parse_issn_record",
    "parse_ltwa_page",
    "parse_search_page",
    "RateLimitError",
    "RecordAttribution",
    "RecordProvenance",
    "RecordsClient",
    "RecordsSyncClient",
    "record_issn",
    "require_issn",
    "SearchClient",
    "SearchHit",
    "SearchPage",
    "SearchSyncClient",
    "TimeoutError",
    "TitleValue",
    "IssnClient",
    "IssnRecord",
    "IssnSettings",
    "IssnSyncClient",
    "IssnUnwrapper",
    "ValidationError",
    "get_settings",
]
