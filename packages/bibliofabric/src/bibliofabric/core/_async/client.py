"""The CORE API v3 client.

``CoreClient`` owns settings resolution and the Bearer-token auth strategy.
``scripts/unasync.py`` generates the sync twin ``CoreSyncClient`` from this
module.
"""

import logging
from functools import cached_property

import httpx
from pydantic import SecretStr

from bibliofabric import BaseApiClient
from bibliofabric.auth import AuthStrategy, NoAuth, StaticTokenAuth
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import CORE_API_BASE_URL, CoreSettings
from ..dialect import CORE_DIALECT
from ..unwrapper import CoreUnwrapper
from .data_providers import DataProvidersResource
from .discovery import DiscoveryResource, RecommendationsResource
from .journals import JournalsResource
from .outputs import OutputsResource
from .works import WorksResource

logger = logging.getLogger(__name__)


def _resolve_auth(token: SecretStr | str | None) -> AuthStrategy:
    """Pick the auth strategy: a Bearer key when one is set, else none."""
    raw = token.get_secret_value() if isinstance(token, SecretStr) else token
    key = (raw or "").strip()
    if key:
        return StaticTokenAuth(key)
    return NoAuth()


class CoreClient(BaseApiClient):
    """Client for the CORE API v3.

    Requests work without a key at the small unauthenticated quota; set
    ``api_key`` (or the ``CORE_API_KEY`` environment variable) to raise it.
    The key travels as an ``Authorization: Bearer`` header.
    """

    def __init__(
        self,
        settings: CoreSettings | None = None,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        auth_strategy: AuthStrategy | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            api_key: CORE API key; overrides the settings value. Pass ``""``
                to force keyless access even when an env key is set.
            base_url: API base URL override (testing).
            auth_strategy: Fully custom auth strategy; takes precedence over
                ``api_key``.
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(settings, CoreSettings, api_key=api_key)
        super().__init__(
            base_url=base_url or CORE_API_BASE_URL,
            settings=resolved,
            unwrapper=CoreUnwrapper(),
            auth=auth_strategy or _resolve_auth(resolved.api_key),
            http_client=http_client,
            cache=cache,
        )
        self._dialect = CORE_DIALECT
        logger.debug("%s initialized.", type(self).__name__)

    @cached_property
    def works(self) -> WorksResource:
        """Search the works corpus and read single works."""
        return WorksResource(self)

    @cached_property
    def outputs(self) -> OutputsResource:
        """Search the outputs corpus and read single outputs."""
        return OutputsResource(self)

    @cached_property
    def journals(self) -> JournalsResource:
        """Search the journals corpus and read single journals."""
        return JournalsResource(self)

    @cached_property
    def data_providers(self) -> DataProvidersResource:
        """Search the data providers and read their harvest stats."""
        return DataProvidersResource(self)

    @cached_property
    def discovery(self) -> DiscoveryResource:
        """Find full text links for repository deposits."""
        return DiscoveryResource(self)

    @cached_property
    def recommendations(self) -> RecommendationsResource:
        """Ask the recommender for a related record."""
        return RecommendationsResource(self)


__all__ = ["CoreClient"]
