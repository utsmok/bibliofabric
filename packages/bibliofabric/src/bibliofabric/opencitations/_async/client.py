"""Async OpenCitations client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient

from ..config import OpenCitationsSettings, get_settings
from ..dialect import OPENCITATIONS_API_BASE_URL
from ..unwrapper import OpenCitationsUnwrapper
from .resources import IndexClient, MetaClient

logger = logging.getLogger(__name__)


class OpenCitationsClient(BaseApiClient):
    """Client for the OpenCitations Index API v2, the Meta API v1, and SPARQL.

    The APIs need no credentials. The documented limit is 180 requests per
    minute per IP address, which the settings pace to 3 requests per
    second. OpenCitations hands out a free Access Token by email and uses
    it to count unique users; the token travels in an ``authorization``
    header, and this client does not manage one. To send one, pass a
    prepared ``httpx.AsyncClient`` that carries the header. The client
    sends ``Accept: application/json`` on every request; ``format="csv"``
    selects the CSV representation regardless of that header. The two
    SPARQL endpoints live on a second host and share the request pacing.
    """

    def __init__(
        self,
        settings: OpenCitationsSettings | None = None,
        *,
        mailto: str | None = None,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            mailto: Contact address for the ``User-Agent``; overrides the
                ``mailto`` value of ``settings``.
            base_url: API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
        """
        resolved = settings or get_settings()
        if mailto is not None:
            resolved = resolved.model_copy(update={"mailto": mailto})
        super().__init__(
            base_url=base_url or OPENCITATIONS_API_BASE_URL,
            settings=resolved,
            unwrapper=OpenCitationsUnwrapper(),
            http_client=http_client,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @cached_property
    def index(self) -> IndexClient:
        """The Index API resource client (citations, references, counts, SPARQL)."""
        return IndexClient(self)

    @cached_property
    def meta(self) -> MetaClient:
        """The Meta API resource client (metadata, authors, editors, SPARQL)."""
        return MetaClient(self)


__all__ = ["OpenCitationsClient"]
