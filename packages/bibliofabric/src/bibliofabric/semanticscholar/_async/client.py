"""Async Semantic Scholar client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx
from pydantic import SecretStr

from bibliofabric import BaseApiClient, HeaderAuth

from ..config import SemanticScholarSettings, get_settings
from ..dialect import SEMANTICSCHOLAR_GRAPH_BASE_URL
from ..unwrapper import SemanticScholarUnwrapper
from .authors import AuthorsClient
from .datasets import DatasetsClient
from .papers import PapersClient
from .patents import PatentsClient
from .recommendations import RecommendationsClient
from .snippets import SnippetsClient

logger = logging.getLogger(__name__)


def _api_key_auth(settings: SemanticScholarSettings) -> HeaderAuth | None:
    """Return the ``x-api-key`` strategy for a non-blank key, else ``None``.

    A blank key is treated like no key: sending an empty ``x-api-key``
    header would earn an HTTP 403 upstream.
    """
    if settings.api_key is None:
        return None
    value = settings.api_key.get_secret_value().strip()
    if not value:
        return None
    return HeaderAuth("x-api-key", value)


class SemanticScholarClient(BaseApiClient):
    """Client for the Semantic Scholar Academic Graph API.

    The API key is optional. When one is set, through the settings or an
    ``api_key`` argument, the client sends it in the ``x-api-key`` header
    on every request and the caller
    gets a guaranteed 1 request per second allocation. Without a key the
    client runs on the shared anonymous pool, where any request may
    answer HTTP 429.
    """

    def __init__(
        self,
        settings: SemanticScholarSettings | None = None,
        *,
        api_key: str | None = None,
        mailto: str | None = None,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            api_key: API key; overrides the settings value. A blank string
                counts as no key and runs the client on the shared pool.
            mailto: Contact address for the ``User-Agent``; overrides the
                settings value.
            base_url: Graph API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
        """
        effective_settings = settings or get_settings()
        overrides: dict[str, str | SecretStr] = {}
        if api_key is not None:
            overrides["api_key"] = SecretStr(api_key)
        if mailto is not None:
            overrides["mailto"] = mailto
        if overrides:
            effective_settings = effective_settings.model_copy(update=overrides)
        super().__init__(
            base_url=base_url or SEMANTICSCHOLAR_GRAPH_BASE_URL,
            settings=effective_settings,
            unwrapper=SemanticScholarUnwrapper(),
            auth=_api_key_auth(effective_settings),
            http_client=http_client,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @cached_property
    def papers(self) -> PapersClient:
        """The papers resource client."""
        return PapersClient(self)

    @cached_property
    def authors(self) -> AuthorsClient:
        """The authors resource client."""
        return AuthorsClient(self)

    @cached_property
    def recommendations(self) -> RecommendationsClient:
        """The recommendations client (its own base URL)."""
        return RecommendationsClient(self)

    @cached_property
    def datasets(self) -> DatasetsClient:
        """The datasets client (its own base URL)."""
        return DatasetsClient(self)

    @cached_property
    def snippets(self) -> SnippetsClient:
        """The snippet search client."""
        return SnippetsClient(self)

    @cached_property
    def patents(self) -> PatentsClient:
        """The patents client."""
        return PatentsClient(self)


__all__ = ["SemanticScholarClient"]
