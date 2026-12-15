"""Async JUFO client; the single source of truth for the sync twin."""

import logging
from functools import cached_property
from typing import override

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import JufoSettings
from ..dialect import JUFO_API_BASE_URL
from ..unwrapper import JufoUnwrapper
from .channels import ChannelsResource
from .resources import (
    BookPublishersResource,
    ConferencesResource,
    JournalsResource,
)
from .v2 import V2Api

logger = logging.getLogger(__name__)


class JufoClient(BaseApiClient):
    """Client for the JUFO publication channel REST API.

    Covers the v1.1 routes and the richer v2 surface under
    :attr:`v2`. The API needs no credentials. The client paces itself
    to 2 requests per second with 2 concurrent requests. ``mailto`` sets
    the contact address in the ``User-Agent``; an explicit argument wins
    over the settings value.
    """

    def __init__(
        self,
        settings: JufoSettings | None = None,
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
        resolved = resolve_settings(settings, JufoSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or JUFO_API_BASE_URL,
            settings=resolved,
            unwrapper=JufoUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    @override
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @cached_property
    def channels(self) -> ChannelsResource:
        """Full publication channel records by JUFO id, plus cross-type search."""
        return ChannelsResource(self)

    @cached_property
    def journals(self) -> JournalsResource:
        """Search narrowed to journals and series."""
        return JournalsResource(self)

    @cached_property
    def book_publishers(self) -> BookPublishersResource:
        """Search narrowed to book publishers."""
        return BookPublishersResource(self)

    @cached_property
    def conferences(self) -> ConferencesResource:
        """Search narrowed to conferences."""
        return ConferencesResource(self)

    @cached_property
    def v2(self) -> V2Api:
        """The v2 API surface: paged full-record search and channel records.

        The v2 routes serve license and open-access fields, localized
        labels, and offset paging with ``_size`` and ``_from``.
        """
        return V2Api(self)


__all__ = ["JufoClient"]
