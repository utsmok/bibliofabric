"""Async HK-dir client; the single source of truth for the sync twin."""

import logging
from functools import cached_property
from http import HTTPStatus
from typing import Any, override

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import HkdirSettings
from ..dialect import HKDIR_API_BASE_URL
from .resources import (
    JournalLevelsResource,
    JournalsResource,
    PublisherLevelsResource,
    PublishersResource,
)

logger = logging.getLogger(__name__)


class HkdirClient(BaseApiClient):
    """Client for the DBH kanalregister API on ``kanalregister.hkdir.no``.

    The publication-channel tables 850 to 853 are open data and need no
    credentials. The client paces requests at half of the catalog cap of
    two per second by default.
    """

    def __init__(
        self,
        settings: HkdirSettings | None = None,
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
        resolved = resolve_settings(settings, HkdirSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or HKDIR_API_BASE_URL,
            settings=resolved,
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @override
    def _parse_body(self, response: httpx.Response) -> Any:
        """Read a 204 answer as an empty list.

        The DBH query routes answer HTTP 204 with no body when a query
        matches no rows; the core JSON decode would raise ``APIError``.
        """
        if response.status_code == HTTPStatus.NO_CONTENT:
            return []
        return super()._parse_body(response)

    @cached_property
    def publishers(self) -> PublishersResource:
        """DBH table 850, the publishers (forlag)."""
        return PublishersResource(self)

    @cached_property
    def journals(self) -> JournalsResource:
        """DBH table 851, the journals (tidsskrift)."""
        return JournalsResource(self)

    @cached_property
    def publisher_levels(self) -> PublisherLevelsResource:
        """DBH table 852, the publisher level per year."""
        return PublisherLevelsResource(self)

    @cached_property
    def journal_levels(self) -> JournalLevelsResource:
        """DBH table 853, the journal level per year."""
        return JournalLevelsResource(self)


__all__ = ["HkdirClient"]
