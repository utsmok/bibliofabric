"""Async NIH RePORTER API v2 client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import NihReporterSettings
from ..dialect import NIHREPORTER_API_BASE_URL
from ..unwrapper import NihReporterUnwrapper
from .projects import ProjectsResource
from .publications import PublicationsResource

logger = logging.getLogger(__name__)


class NihReporterClient(BaseApiClient):
    """Client for the NIH RePORTER API v2.

    The API serves public domain data of the United States government and
    needs no credentials. The client paces itself at one request per second
    by default, the rate the NIH RePORTER API site recommends.
    """

    def __init__(
        self,
        settings: NihReporterSettings | None = None,
        *,
        mailto: str | None = None,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            mailto: Contact address for the ``User-Agent``; overrides the
                ``mailto`` value of ``settings``.
            base_url: API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(settings, NihReporterSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or NIHREPORTER_API_BASE_URL,
            settings=resolved,
            unwrapper=NihReporterUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @cached_property
    def projects(self) -> ProjectsResource:
        """The projects search resource."""
        return ProjectsResource(self)

    @cached_property
    def publications(self) -> PublicationsResource:
        """The publications search resource."""
        return PublicationsResource(self)


__all__ = ["NihReporterClient"]
