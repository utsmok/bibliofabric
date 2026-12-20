"""Async Thoth Open Metadata GraphQL client; source of truth for the sync twin."""

import logging
from functools import cached_property
from typing import Any

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import ThothSettings
from ..dialect import THOTH_API_BASE_URL
from .resources import BooksResource, PublishersResource, WorksResource, _gql

logger = logging.getLogger(__name__)


class ThothClient(BaseApiClient):
    """Client for the public Thoth Open Metadata GraphQL API (``https://api.thoth.pub/graphql``)."""

    def __init__(
        self,
        settings: ThothSettings | None = None,
        *,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
        mailto: str | None = None,
    ) -> None:
        """Build the client."""
        resolved = resolve_settings(settings, ThothSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or THOTH_API_BASE_URL,
            settings=resolved,
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        return {"Accept": "application/json", "Content-Type": "application/json"}

    async def graphql(
        self, query: str, variables: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """Run a raw GraphQL query and return its ``data`` object."""
        return await _gql(self, query, variables)

    @cached_property
    def works(self) -> WorksResource:
        """Thoth works queries."""
        return WorksResource(self)

    @cached_property
    def books(self) -> BooksResource:
        """Thoth books queries."""
        return BooksResource(self)

    @cached_property
    def publishers(self) -> PublishersResource:
        """Thoth publishers queries."""
        return PublishersResource(self)


__all__ = ["ThothClient"]
