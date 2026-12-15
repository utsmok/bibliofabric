"""Async DOAJ client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import DoajSettings
from ..dialect import DOAJ_API_BASE_URL
from ..unwrapper import DoajUnwrapper
from .articles import ArticlesResource
from .journals import JournalsResource

logger = logging.getLogger(__name__)


class DoajClient(BaseApiClient):
    """Client for the DOAJ API version 4.

    The search routes need no credentials. The client sends ``Accept:
    application/json`` on every request and paces requests at half of the
    documented limit of two per second by default.
    """

    def __init__(
        self,
        settings: DoajSettings | None = None,
        *,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
        mailto: str | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            base_url: API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
            mailto: Contact address for the ``User-Agent``; overrides the
                ``mailto`` value of ``settings``.
        """
        resolved = resolve_settings(settings, DoajSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or DOAJ_API_BASE_URL,
            settings=resolved,
            unwrapper=DoajUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @cached_property
    def journals(self) -> JournalsResource:
        """The journals resource client."""
        return JournalsResource(self)

    @cached_property
    def articles(self) -> ArticlesResource:
        """The articles resource client."""
        return ArticlesResource(self)


__all__ = ["DoajClient"]
