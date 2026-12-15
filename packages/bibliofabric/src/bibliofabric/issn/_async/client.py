"""Async ISSN Portal client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import IssnSettings
from ..unwrapper import IssnUnwrapper
from .ltwa import LtwaResource
from .resources import IssnLResource, RecordsResource

logger = logging.getLogger(__name__)


class IssnClient(BaseApiClient):
    """Client for the ISSN Portal (``https://portal.issn.org``).

    All wrapped routes are free and need no credentials. The client sends
    ``Accept: application/ld+json`` on every request; the record routes
    answer JSON-LD through content negotiation and the HTML routes (the
    Portal search and the LTWA table) answer HTML regardless, which their
    resources parse.
    """

    def __init__(
        self,
        settings: IssnSettings | None = None,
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
            base_url: Base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(settings, IssnSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or "https://portal.issn.org",
            settings=resolved,
            unwrapper=IssnUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON-LD representation."""
        return {"Accept": "application/ld+json"}

    @cached_property
    def records(self) -> RecordsResource:
        """The ``/resource/ISSN`` record client."""
        return RecordsResource(self)

    @cached_property
    def issn_l(self) -> IssnLResource:
        """The ``/resource/ISSN-L`` cluster client."""
        return IssnLResource(self)

    @cached_property
    def ltwa(self) -> LtwaResource:
        """The list of Title Word Abbreviations."""
        return LtwaResource(self)


__all__ = ["IssnClient"]
