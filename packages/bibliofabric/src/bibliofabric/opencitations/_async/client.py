"""Async OpenCitations client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx
from pydantic import SecretStr

from bibliofabric import BaseApiClient, HeaderAuth, NoAuth
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import OpenCitationsSettings
from ..dialect import OPENCITATIONS_API_BASE_URL
from .resources import IndexResource, MetaResource

logger = logging.getLogger(__name__)


class OpenCitationsClient(BaseApiClient):
    """Client for the OpenCitations Index API v2, the Meta API v1, and SPARQL.

    The APIs need no credentials. The documented limit is 180 requests per
    minute per IP address, which the settings pace to 3 requests per
    second. OpenCitations hands out a free Access Token by email and uses
    it to count unique users; when ``access_token`` (or
    ``OPENCITATIONS_ACCESS_TOKEN``) is set, the client sends it in the
    ``authorization`` header via :class:`bibliofabric.HeaderAuth` (with
    redaction). The client sends ``Accept: application/json`` on every
    request; ``output_format="csv"`` selects the CSV representation
    regardless of that header. The two SPARQL endpoints live on a second
    host and share the request pacing.
    """

    def __init__(
        self,
        settings: OpenCitationsSettings | None = None,
        *,
        access_token: str | SecretStr | None = None,
        mailto: str | None = None,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            access_token: Optional OpenCitations Access Token; overrides
                ``settings.access_token``. Pass ``""`` to force anonymous
                access even when settings carry a token.
            mailto: Contact address for the ``User-Agent``; overrides the
                ``mailto`` value of ``settings``.
            base_url: API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(settings, OpenCitationsSettings, mailto=mailto)
        raw_token = resolved.access_token if access_token is None else access_token
        token_value = (
            raw_token.get_secret_value()
            if isinstance(raw_token, SecretStr)
            else raw_token
        )
        token = (token_value or "").strip() or None
        super().__init__(
            base_url=base_url or OPENCITATIONS_API_BASE_URL,
            settings=resolved,
            auth=HeaderAuth("authorization", token) if token else NoAuth(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @cached_property
    def index(self) -> IndexResource:
        """The Index API resource client (citations, references, counts, SPARQL)."""
        return IndexResource(self)

    @cached_property
    def meta(self) -> MetaResource:
        """The Meta API resource client (metadata, authors, editors, SPARQL)."""
        return MetaResource(self)


__all__ = ["OpenCitationsClient"]
