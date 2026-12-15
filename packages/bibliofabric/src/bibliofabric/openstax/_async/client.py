"""Async OpenStax client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import OpenStaxSettings
from ..dialect import OPENSTAX_BASE_URL
from ..unwrapper import OpenStaxUnwrapper
from .resources import BooksResource

logger = logging.getLogger(__name__)


class OpenStaxClient(BaseApiClient):
    """Client for the OpenStax public CMS API (Wagtail pages).

    The API needs no credentials; the catalog of OpenStax textbooks is
    public. Requests go to ``https://openstax.org/apps/cms/api/v2`` and
    carry a descriptive ``User-Agent`` built from the package metadata.
    """

    def __init__(
        self,
        settings: OpenStaxSettings | None = None,
        *,
        mailto: str | None = None,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            mailto: Contact address; overrides the settings value and lands
                in the ``User-Agent``.
            base_url: API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(settings, OpenStaxSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or OPENSTAX_BASE_URL,
            settings=resolved,
            unwrapper=OpenStaxUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request."""
        return {"Accept": "application/json"}

    @cached_property
    def books(self) -> BooksResource:
        """The books resource: the catalog listing and page records."""
        return BooksResource(self)


__all__ = ["OpenStaxClient"]
