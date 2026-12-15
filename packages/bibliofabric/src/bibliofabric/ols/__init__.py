"""bibliofabric.ols: Python interface for the EBI Ontology Lookup Service 4."""

from ._async.client import OlsClient
from ._async.terms import TermsResource
from ._sync.client import OlsSyncClient
from ._sync.terms import TermsSyncResource
from .config import OlsSettings
from .dialect import OLS_API_BASE_URL, OLS_DIALECT, OLS_SEARCH_PATH, OLS_SELECT_PATH
from .models import OlsTerm

__all__ = [
    "OLS_API_BASE_URL",
    "OLS_DIALECT",
    "OLS_SEARCH_PATH",
    "OLS_SELECT_PATH",
    "OlsClient",
    "OlsSettings",
    "OlsSyncClient",
    "OlsTerm",
    "TermsResource",
    "TermsSyncResource",
]
