"""Async Yiigle client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import YiigleSettings
from ..dialect import YIIGLE_API_BASE_URL
from ..unwrapper import YiigleUnwrapper
from .works import WorksResource

logger = logging.getLogger(__name__)


class YiigleClient(BaseApiClient):
    """Client for the Yiigle full-text platform (中华医学期刊网).

    Yiigle is the article platform of the Chinese Medical Association's
    journal family (``www.yiigle.com``), the largest body of Chinese
    medical journals. It serves titles, authors, abstracts, keywords,
    DOIs, and citation counts without credentials. The platform carries
    no documented API contract, so this client speaks the JSON endpoint
    behind the site's own search page; see the upstream quirks page of
    the docs for the details that observation, not documentation,
    established.

    The client paces itself to one request per second with two concurrent
    requests; both are tunable through ``YiigleSettings``.
    """

    def __init__(
        self,
        settings: YiigleSettings | None = None,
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
        resolved = resolve_settings(settings, YiigleSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or YIIGLE_API_BASE_URL,
            settings=resolved,
            unwrapper=YiigleUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @cached_property
    def works(self) -> WorksResource:
        """The article search resource."""
        return WorksResource(self)


__all__ = ["YiigleClient"]
