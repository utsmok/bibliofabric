"""The NASA ADS API client.

``NasAdsClient`` resolves the settings and the ``Authorization: Bearer``
token that every ADS route needs. ``scripts/unasync.py`` generates the sync
twin ``NasAdsSyncClient`` from this module."""

import logging
from functools import cached_property
from typing import ClassVar

import httpx
from pydantic import SecretStr

from bibliofabric import BaseApiClient
from bibliofabric.auth import AuthStrategy, StaticTokenAuth
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings
from bibliofabric.exceptions import ConfigurationError

from ..config import NasAdsSettings
from ..dialect import NASADS_API_BASE_URL
from ..unwrapper import NasAdsUnwrapper
from .exports import ExportsResource
from .libraries import LibrariesResource
from .metrics import MetricsResource
from .records import RecordsResource
from .tokens import TokensResource
from .vault import VaultResource

logger = logging.getLogger(__name__)


def _resolve_auth(
    settings: NasAdsSettings,
    token: str | SecretStr | None,
    auth_strategy: AuthStrategy | None,
) -> AuthStrategy:
    """Pick the auth strategy: an explicit strategy, a token, or an error.

    Every ADS route needs a token, so a client without one refuses to start
    instead of failing on the first request.
    """
    if auth_strategy is not None:
        return auth_strategy
    candidate = token if token is not None else settings.api_token
    value = (
        candidate.get_secret_value() if isinstance(candidate, SecretStr) else candidate
    )
    if value is not None and value.strip():
        return StaticTokenAuth(value.strip())
    raise ConfigurationError(
        "The NASA ADS API needs a token on every request. Set api_token on "
        "NasAdsSettings, pass token=, or export NASADS_API_TOKEN. Get a "
        "token at https://ui.adsabs.harvard.edu/user/settings/token."
    )


class NasAdsClient(BaseApiClient):
    """Client for the NASA ADS Developer API.

    The client paces itself at one request per second on one connection by
    default. It routes ``search/query`` requests into the ``"search"`` rate
    class and ``search/bigquery`` requests into ``"bigquery"``, caps those
    classes at their documented daily quotas (5,000 and about 100 requests
    per day), and gates further sends of a class on the ``X-RateLimit-*``
    headers until the reset ADS reports (midnight UTC). Every route needs a
    token; see :class:`bibliofabric.nasads.config.NasAdsSettings` and the
    ``quota_exceeded`` and ``max_quota_wait`` settings for the wait-or-raise
    choice.
    """

    quota_headers: ClassVar[tuple[str, str, str] | None] = (
        "X-RateLimit-Limit",
        "X-RateLimit-Remaining",
        "X-RateLimit-Reset",
    )
    quota_reset_epoch: ClassVar[bool] = True

    def __init__(
        self,
        settings: NasAdsSettings | None = None,
        *,
        token: str | SecretStr | None = None,
        auth_strategy: AuthStrategy | None = None,
        mailto: str | None = None,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            token: ADS API token; overrides the ``api_token`` of ``settings``.
            auth_strategy: Prebuilt auth strategy; overrides ``token``.
            mailto: Contact address for the ``User-Agent``; overrides the
                ``mailto`` value of ``settings``.
            base_url: API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(settings, NasAdsSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or NASADS_API_BASE_URL,
            settings=resolved,
            unwrapper=NasAdsUnwrapper(),
            auth=_resolve_auth(resolved, token, auth_strategy),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    def _rate_class(self, request: httpx.Request) -> str:
        """Route requests into the per-endpoint classes the daily quotas use.

        ``search/query`` carries the daily search quota and ``search/bigquery``
        the bigquery quota; every other route stays in the ``"default"``
        class, paced at the uniform one request per second.
        """
        path = request.url.path
        if path.endswith("search/bigquery"):
            return "bigquery"
        if path.endswith("search/query"):
            return "search"
        return "default"

    @cached_property
    def records(self) -> RecordsResource:
        """The bibliographic record search resource."""
        return RecordsResource(self)

    @cached_property
    def tokens(self) -> TokensResource:
        """The query tokenization resource."""
        return TokensResource(self)

    @cached_property
    def exports(self) -> ExportsResource:
        """The citation format export resource."""
        return ExportsResource(self)

    @cached_property
    def metrics(self) -> MetricsResource:
        """The citation metrics resource."""
        return MetricsResource(self)

    @cached_property
    def libraries(self) -> LibrariesResource:
        """The libraries (biblib) read resource."""
        return LibrariesResource(self)

    @cached_property
    def vault(self) -> VaultResource:
        """The stored-query (vault) read resource."""
        return VaultResource(self)


__all__ = ["NasAdsClient"]
