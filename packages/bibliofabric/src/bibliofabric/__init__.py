"""bibliofabric: shared core for scholarly API client libraries.

The framework owns HTTP, auth, retries, throttling, error mapping, paging,
batch retrieval, identifier normalization, and typed resources. Concrete
client libraries supply the API-specific settings, dialect, unwrapper, models,
and resource subclasses.
"""

from importlib.metadata import PackageNotFoundError, version as _package_version

try:
    __version__ = _package_version("bibliofabric")
except PackageNotFoundError:
    __version__ = "0.0.0"
__author__ = "Samuel Mok"
__email__ = "s.mok@utwente.nl"

from ._async.client import PLUMBING_METHODS, BaseApiClient
from ._async.oai import OaiPmhResource
from ._async.resources import OnError, Resource, unsupported_operation
from ._sync.client import BaseApiSyncClient
from ._sync.oai import OaiPmhSyncResource
from ._sync.resources import SyncResource
from .auth import (
    AuthStrategy,
    BasicAuth,
    ClientCredentialsAuth,
    HeaderAuth,
    NoAuth,
    QueryParameterAuth,
    RefreshTokenAuth,
    StaticTokenAuth,
    TokenAuthMethod,
)
from .cache import CacheEntry, MemoryCache, ResponseCache, SqliteCache
from .config import BaseApiSettings, disable_retries
from .decode import decode_xml
from .exceptions import (
    APIError,
    AuthError,
    BadResumptionTokenError,
    BibliofabricError,
    BlockedError,
    ConfigurationError,
    NetworkError,
    NotFoundError,
    OaiRequestError,
    QuotaExhaustedError,
    RateLimitError,
    RetiredApiError,
    TimeoutError,
    ValidationError,
    WithheldError,
    attached_request,
    validate_model,
)
from .ids import (
    is_ark,
    is_doi,
    is_lei,
    is_raid,
    is_spdx,
    is_swhid,
    normalize_ark,
    normalize_arxiv,
    normalize_doi,
    normalize_gnd,
    normalize_isbn,
    normalize_isni,
    normalize_issn,
    normalize_lei,
    normalize_orcid,
    normalize_pmcid,
    normalize_pmid,
    normalize_raid,
    normalize_ror,
    normalize_spdx,
    normalize_swhid,
    normalize_viaf,
    normalize_wikidata_qid,
)
from .oai import OaiError, OaiPage
from .oai_cerif import (
    CerifEntity,
    CerifOrgUnit,
    CerifPerson,
    CerifProduct,
    CerifProject,
    CerifPublication,
)
from .paging import Page, QueryDialect, parse_link_header
from .types import SafeInt, SafeList, SafeStr
from .unwrap import JsonApiUnwrapper, NullUnwrapper, ResponseUnwrapper

__all__ = [
    "__author__",
    "__email__",
    "__version__",
    "APIError",
    "AuthError",
    "AuthStrategy",
    "BadResumptionTokenError",
    "BaseApiClient",
    "BaseApiSettings",
    "BaseApiSyncClient",
    "BasicAuth",
    "BibliofabricError",
    "BlockedError",
    "CacheEntry",
    "CerifEntity",
    "CerifOrgUnit",
    "CerifPerson",
    "CerifProduct",
    "CerifProject",
    "CerifPublication",
    "ClientCredentialsAuth",
    "ConfigurationError",
    "HeaderAuth",
    "JsonApiUnwrapper",
    "MemoryCache",
    "NullUnwrapper",
    "NetworkError",
    "NoAuth",
    "NotFoundError",
    "OaiError",
    "OaiPage",
    "OaiPmhResource",
    "OaiPmhSyncResource",
    "OaiRequestError",
    "OnError",
    "Page",
    "PLUMBING_METHODS",
    "QueryDialect",
    "QueryParameterAuth",
    "QuotaExhaustedError",
    "RateLimitError",
    "RetiredApiError",
    "RefreshTokenAuth",
    "Resource",
    "ResponseCache",
    "ResponseUnwrapper",
    "SafeInt",
    "SafeList",
    "SafeStr",
    "SqliteCache",
    "StaticTokenAuth",
    "SyncResource",
    "TimeoutError",
    "TokenAuthMethod",
    "ValidationError",
    "WithheldError",
    "attached_request",
    "decode_xml",
    "disable_retries",
    "is_ark",
    "is_doi",
    "is_lei",
    "is_raid",
    "is_spdx",
    "is_swhid",
    "normalize_ark",
    "normalize_arxiv",
    "normalize_doi",
    "normalize_gnd",
    "normalize_isbn",
    "normalize_isni",
    "normalize_issn",
    "normalize_lei",
    "normalize_orcid",
    "normalize_pmcid",
    "normalize_pmid",
    "normalize_raid",
    "normalize_ror",
    "normalize_spdx",
    "normalize_swhid",
    "normalize_viaf",
    "normalize_wikidata_qid",
    "parse_link_header",
    "unsupported_operation",
    "validate_model",
]
