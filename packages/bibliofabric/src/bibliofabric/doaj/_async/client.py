"""Async DOAJ client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient

from ..config import DoajSettings, get_settings
from ..dialect import DOAJ_API_BASE_URL
from ..unwrapper import DoajUnwrapper
from .articles import ArticlesClient
from .base import DoajResourceClient
from .journals import JournalsClient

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
            base_url=base_url or DOAJ_API_BASE_URL,
            settings=resolved,
            unwrapper=DoajUnwrapper(),
            http_client=http_client,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @cached_property
    def journals(self) -> JournalsClient:
        """The journals resource client."""
        return JournalsClient(self)

    @cached_property
    def articles(self) -> ArticlesClient:
        """The articles resource client."""
        return ArticlesClient(self)


__all__ = ["DoajClient", "DoajResourceClient"]
