"""Async bioRxiv and medRxiv client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import RxivSettings
from ..dialect import BIORXIV_API_BASE_URL
from ..unwrapper import RxivUnwrapper
from .routes import (
    DetailsResource,
    FundersResource,
    PublishedResource,
    StatisticsResource,
)

logger = logging.getLogger(__name__)


class RxivClient(BaseApiClient):
    """Client for the bioRxiv and medRxiv API (``https://api.biorxiv.org``).

    One client serves both preprint servers; most methods take ``server``
    (``biorxiv`` or ``medrxiv``). The API needs no credentials.
    """

    def __init__(
        self,
        settings: RxivSettings | None = None,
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
        resolved = resolve_settings(settings, RxivSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or BIORXIV_API_BASE_URL,
            settings=resolved,
            unwrapper=RxivUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @cached_property
    def details(self) -> DetailsResource:
        """Preprint metadata: by DOI, by date range, and the newest posts."""
        return DetailsResource(self)

    @cached_property
    def published(self) -> PublishedResource:
        """Links from preprints to the journal articles they became."""
        return PublishedResource(self)

    @cached_property
    def funders(self) -> FundersResource:
        """Preprints filtered by a funder ROR id."""
        return FundersResource(self)

    @cached_property
    def statistics(self) -> StatisticsResource:
        """Content and usage statistics."""
        return StatisticsResource(self)


__all__ = ["RxivClient"]
