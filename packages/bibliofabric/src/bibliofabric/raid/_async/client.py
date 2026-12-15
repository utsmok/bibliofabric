"""Async RAiD Federation API client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import RaidSettings
from ..dialect import RAID_API_BASE_URL
from ..unwrapper import RaidUnwrapper
from .raids import RaidsResource, ServicePointsResource

logger = logging.getLogger(__name__)


class RaidClient(BaseApiClient):
    """Client for the RAiD Federation API at ``https://api.raid.org``.

    The API is public and read-only; it serves the open-access RAiDs of
    the federated registration agencies and needs no credentials.
    ``mailto`` sets the contact address in the ``User-Agent``; an explicit
    argument wins over the settings value.
    """

    def __init__(
        self,
        settings: RaidSettings | None = None,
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
            base_url: API base URL override (testing; the demo server lives
                at ``https://api.demo.raid.org``).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(settings, RaidSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or RAID_API_BASE_URL,
            settings=resolved,
            unwrapper=RaidUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @cached_property
    def raids(self) -> RaidsResource:
        """The RAiD search and lookup resource."""
        return RaidsResource(self)

    @cached_property
    def service_points(self) -> ServicePointsResource:
        """The service point directory of the federated agencies."""
        return ServicePointsResource(self)


__all__ = ["RaidClient"]
