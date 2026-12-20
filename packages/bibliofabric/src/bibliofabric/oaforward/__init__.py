"""bibliofabric.oaforward: Python client for the OA Forward Registry CSV."""

from ._async.client import OaForwardClient
from ._async.resources import AgreementsResource
from ._sync.client import OaForwardSyncClient
from ._sync.resources import AgreementsSyncResource
from .config import OaForwardSettings
from .dialect import OAFORWARD_BASE_URL, OAFORWARD_REGISTRY_URL
from .models import OaForwardAgreement, OaForwardRegistry
from .registry_csv import iter_registry_rows

__all__ = [
    "AgreementsResource",
    "AgreementsSyncResource",
    "OAFORWARD_BASE_URL",
    "OAFORWARD_REGISTRY_URL",
    "OaForwardAgreement",
    "OaForwardClient",
    "OaForwardRegistry",
    "OaForwardSettings",
    "OaForwardSyncClient",
    "iter_registry_rows",
]
