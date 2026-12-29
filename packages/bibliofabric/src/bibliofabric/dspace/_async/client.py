"""Async DSpace client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient, ConfigurationError
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import DspaceSettings, api_url
from .resources.bitstreams import BitstreamsResource
from .resources.items import ItemsResource

logger = logging.getLogger(__name__)


class DspaceClient(BaseApiClient):
    """Client for the REST API of a DSpace 7 installation.

    ``DSPACE_BASE_URL`` (or the ``base_url`` argument) names the
    installation, for example ``https://dspace.mit.edu``; the client talks
    to its REST API under ``/server/api``. The same API serves every DSpace 7
    installation, so there is no default. ``client.items`` finds an item
    behind its handle or DOI and lists its bundles and files;
    ``client.bitstreams`` reads one bitstream and downloads it. Public reads
    need no credential.
    """

    def __init__(
        self,
        settings: DspaceSettings | None = None,
        *,
        base_url: str | None = None,
        mailto: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the
                environment, which needs ``DSPACE_BASE_URL``.
            base_url: Root URL of the installation; overrides the settings
                value.
            mailto: Contact address placed in the ``User-Agent`` header;
                overrides ``settings.mailto``.
            http_client: Optional pre-configured ``httpx.AsyncClient``
                (caller retains ownership and is responsible for closing
                it).
            cache: Optional ``ResponseCache``; a passed cache stays
                caller-owned (the client closes only caches it built itself).
        """
        resolved = resolve_settings(
            settings, DspaceSettings, base_url=base_url, mailto=mailto
        )
        root = resolved.base_url
        if not root:
            raise ConfigurationError(
                "DSPACE_BASE_URL must name the DSpace installation, for example "
                "https://dspace.mit.edu."
            )
        super().__init__(
            base_url=api_url(root),
            settings=resolved,
            http_client=http_client,
            cache=cache,
        )
        self._installation_url = root
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def installation_url(self) -> str:
        """The root URL of the installation, as the settings name it."""
        return self._installation_url

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @cached_property
    def items(self) -> ItemsResource:
        """The items: find one by handle or DOI, list its bundles and files."""
        return ItemsResource(self)

    @cached_property
    def bitstreams(self) -> BitstreamsResource:
        """The bitstreams: read one and download its content."""
        return BitstreamsResource(self)


__all__ = ["DspaceClient"]
