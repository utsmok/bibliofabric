"""Async Semantic Scholar client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx
from pydantic import SecretStr

from bibliofabric import BaseApiClient, HeaderAuth
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import SemanticScholarSettings
from ..dialect import SEMANTICSCHOLAR_GRAPH_BASE_URL
from ..unwrapper import SemanticScholarUnwrapper
from .authors import AuthorsResource
from .datasets import DatasetsResource
from .papers import PapersResource
from .patents import PatentsResource
from .recommendations import RecommendationsResource
from .snippets import SnippetsResource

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
        datasets_base_url: str | None = None,
        recommendations_base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            api_key: API key; overrides the settings value. A blank string
                counts as no key and runs the client on the shared pool.
            mailto: Contact address for the ``User-Agent``; overrides the
                settings value.
            base_url: Graph API base URL override (testing).
            datasets_base_url: Datasets API base URL override (testing);
                defaults to ``/datasets/v1`` on the API host.
            recommendations_base_url: Recommendations API base URL override
                (testing); defaults to ``/recommendations/v1`` on the API host.
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        effective_settings = resolve_settings(
            settings,
            SemanticScholarSettings,
            mailto=mailto,
            api_key=SecretStr(api_key) if api_key is not None else None,
        )
        super().__init__(
            base_url=base_url or SEMANTICSCHOLAR_GRAPH_BASE_URL,
            settings=effective_settings,
            unwrapper=SemanticScholarUnwrapper(),
            auth=_api_key_auth(effective_settings),
            http_client=http_client,
            cache=cache,
        )
        self._datasets_base_url = datasets_base_url
        self._recommendations_base_url = recommendations_base_url
        logger.debug("%s initialized.", type(self).__name__)

    @cached_property
    def papers(self) -> PapersResource:
        """The papers resource."""
        return PapersResource(self)

    @cached_property
    def authors(self) -> AuthorsResource:
        """The authors resource."""
        return AuthorsResource(self)

    @cached_property
    def recommendations(self) -> RecommendationsResource:
        """The recommendations resource (its own base URL)."""
        return RecommendationsResource(self, base_url=self._recommendations_base_url)

    @cached_property
    def datasets(self) -> DatasetsResource:
        """The datasets resource (its own base URL)."""
        return DatasetsResource(self, base_url=self._datasets_base_url)

    @cached_property
    def snippets(self) -> SnippetsResource:
        """The snippet search resource."""
        return SnippetsResource(self)

    @cached_property
    def patents(self) -> PatentsResource:
        """The patents resource."""
        return PatentsResource(self)


__all__ = ["SemanticScholarClient"]
