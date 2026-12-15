"""Async NSSD client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import NssdSettings
from ..dialect import NSSD_API_BASE_URL
from ..unwrapper import NssdUnwrapper
from .works import WorksResource

logger = logging.getLogger(__name__)


class NssdClient(BaseApiClient):
    """Client for the National Social Sciences Database (NSSD).

    NSSD is the portal of the National Philosophy and Social Science
    Documentation Center (``ncpssd.cn``), a publicly funded service that
    serves Chinese social sciences and humanities literature without
    credentials. The database carries no documented API contract, so this
    client speaks the form endpoint of the portal's own search interface;
    see the upstream quirks page of the docs for the details that
    observation, not documentation, established.

    The client paces itself to one request per second with two concurrent
    requests; both are tunable through ``NssdSettings``. The copyright
    statement of the portal forbids systematic or bulk downloading and
    asks for attribution to 国家哲学社会科学文献中心 when content is reused.
    """

    def __init__(
        self,
        settings: NssdSettings | None = None,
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
        resolved = resolve_settings(settings, NssdSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or NSSD_API_BASE_URL,
            settings=resolved,
            unwrapper=NssdUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @cached_property
    def works(self) -> WorksResource:
        """The literature search resource."""
        return WorksResource(self)


__all__ = ["NssdClient"]
