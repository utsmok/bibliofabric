"""Async Zenodo client; the single source of truth for the sync twin."""

import logging
from functools import cached_property
from typing import override

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.auth import NoAuth, StaticTokenAuth

from ..config import ZenodoSettings, get_settings
from ..dialect import (
    ZENODO_API_BASE_URL,
    ZENODO_SEARCH_RATE_CLASS,
    dialect_for,
    is_search_route,
)
from ..unwrapper import ZenodoUnwrapper
from .communities import ZenodoCommunitiesClient
from .oai import OaiClient
from .records import ZenodoRecordsClient
from .vocabularies import VocabulariesClient

logger = logging.getLogger(__name__)


class ZenodoClient(BaseApiClient):
    """Client for the Zenodo REST API and its OAI-PMH endpoint.

    Public reads need no credentials. With ``api_token`` set the client
    sends ``Authorization: Bearer`` on every request and allows the larger
    authenticated page size. The client sends ``Accept: application/json``
    and a ``User-Agent`` on every request; Zenodo rejects requests without
    a ``User-Agent``.

    Credentials resolve in the constructor: an explicit ``api_token`` or
    ``mailto`` argument wins, then :class:`ZenodoSettings`.
    """

    def __init__(
        self,
        settings: ZenodoSettings | None = None,
        *,
        api_token: str | None = None,
        mailto: str | None = None,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            api_token: Zenodo access token; overrides the settings value.
                Pass ``""`` to force anonymous access even when the settings
                carry a token.
            mailto: Contact address; overrides the settings value and lands
                in the ``User-Agent``.
            base_url: API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
        """
        resolved = settings or get_settings()
        if mailto is not None:
            resolved = resolved.model_copy(update={"mailto": mailto})
        raw_token = resolved.api_token if api_token is None else api_token
        token = (raw_token or "").strip() or None
        super().__init__(
            base_url=base_url or ZENODO_API_BASE_URL,
            settings=resolved,
            unwrapper=ZenodoUnwrapper(),
            auth=StaticTokenAuth(token) if token else NoAuth(),
            http_client=http_client,
        )
        self._dialect = dialect_for(token)
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @override
    def rate_class(self, request: httpx.Request) -> str:
        """Pace the two search routes in their own class.

        Callers without a token get 30 search requests per minute, far
        fewer than the 133 of the other routes, so the record search and
        the search over the records of one community get the ``search``
        rate class of :attr:`ZenodoSettings.rate_limits`.
        """
        if is_search_route(request.url.path, httpx.URL(self.base_url).path):
            return ZENODO_SEARCH_RATE_CLASS
        return "default"

    @cached_property
    def records(self) -> ZenodoRecordsClient:
        """The records resource client."""
        return ZenodoRecordsClient(self, dialect=self._dialect)

    @cached_property
    def communities(self) -> ZenodoCommunitiesClient:
        """The communities resource client."""
        return ZenodoCommunitiesClient(self, dialect=self._dialect)

    @cached_property
    def vocabularies(self) -> VocabulariesClient:
        """The vocabularies resource client."""
        return VocabulariesClient(self)

    @cached_property
    def oai(self) -> OaiClient:
        """The OAI-PMH client for ``https://zenodo.org/oai2d``."""
        return OaiClient(self)


__all__ = ["ZenodoClient"]
