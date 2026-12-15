"""Async BASE client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient, NoAuth, QueryParameterAuth, decode_xml
from bibliofabric.auth import AuthStrategy
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import BaseSettings
from ..dialect import BASE_API_BASE_URL
from ..solr import parse_search_response
from ..unwrapper import BaseUnwrapper
from .documents import DocumentsResource
from .repositories import RepositoriesResource

logger = logging.getLogger(__name__)


class BaseClient(BaseApiClient):
    """Client for the BASE HTTP interface.

    Access is credential-gated: the interface answers only requests from a
    whitelisted IP or IP range, or requests carrying an ``apikey`` parameter.
    ``api_key`` (settings key ``BASE_API_KEY``) feeds that parameter and is
    sent with, and redacted from the messages of, every request. The client
    always reads the XML answer format, so it sends no ``format`` parameter;
    answers arrive as Solr XML and are parsed into typed models.
    """

    def __init__(
        self,
        settings: BaseSettings | None = None,
        *,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
        api_key: str | None = None,
        mailto: str | None = None,
        auth_strategy: AuthStrategy | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            base_url: API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
            api_key: The ``apikey`` parameter value; an explicit value wins
                over the settings ``api_key``.
            mailto: Contact address appended to the ``User-Agent``; an
                explicit value overrides the settings ``mailto``.
            auth_strategy: Custom auth strategy; ``None`` builds the
                ``apikey`` query-parameter strategy from ``api_key``.
        """
        resolved = resolve_settings(settings, BaseSettings, mailto=mailto)
        if api_key is not None:
            key = api_key.strip() or None
        elif resolved.api_key is not None:
            key = resolved.api_key.get_secret_value().strip() or None
        else:
            key = None
        if auth_strategy is not None:
            auth = auth_strategy
        else:
            auth = QueryParameterAuth("apikey", key) if key else NoAuth()
        super().__init__(
            base_url=base_url or BASE_API_BASE_URL,
            settings=resolved,
            unwrapper=BaseUnwrapper(),
            auth=auth,
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the XML representation."""
        return {"Accept": "application/xml"}

    def _parse_body(self, response: httpx.Response) -> dict:
        """Parse the Solr XML body of ``response`` into a dict."""
        return parse_search_response(decode_xml(response))

    @cached_property
    def documents(self) -> DocumentsResource:
        """The ``PerformSearch`` resource: document queries and lookups."""
        return DocumentsResource(self)

    @cached_property
    def repositories(self) -> RepositoriesResource:
        """The ``ListRepositories`` and ``ListProfile`` directory client."""
        return RepositoriesResource(self)


__all__ = ["BaseClient"]
