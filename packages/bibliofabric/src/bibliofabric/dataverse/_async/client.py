"""Async Dataverse client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.auth import HeaderAuth, NoAuth
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import DataverseSettings
from ..dialect import DATAVERSE_KEY_HEADER
from ..unwrapper import DataverseUnwrapper
from .access import AccessResource
from .datasets import DatasetsResource
from .dataverses import DataversesResource
from .files import FilesResource
from .info import InfoResource
from .metrics import MetricsResource
from .search import SearchResource

logger = logging.getLogger(__name__)


class DataverseClient(BaseApiClient):
    """Client for the Dataverse native API and search API.

    The default base URL points at the Harvard installation
    (``https://dataverse.harvard.edu/api/v1/``); the same API serves
    every Dataverse installation, so pass ``base_url`` (or set
    ``DATAVERSE_BASE_URL``) to talk to another one.

    Public reads need no credentials. With ``api_key`` set the client
    sends ``X-Dataverse-key`` on every request, which unlocks private
    data and the draft versions; the write routes (create dataset, upload
    file, publish, collection management) are out of scope.

    Credentials resolve in the constructor: an explicit ``api_key``
    argument wins, then :class:`DataverseSettings`. An empty string
    forces anonymous access.
    """

    def __init__(
        self,
        settings: DataverseSettings | None = None,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        mailto: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the
                environment.
            api_key: Dataverse API token; overrides the settings value.
                Pass ``""`` to force anonymous access even when the
                settings carry a key.
            base_url: API base URL override; the default points at the
                Harvard installation.
            mailto: Contact address placed in the ``User-Agent`` header;
                overrides ``settings.mailto``.
            http_client: Optional pre-configured ``httpx.AsyncClient``
                (caller retains ownership and is responsible for closing
                it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(
            settings, DataverseSettings, base_url=base_url, mailto=mailto
        )
        raw_key = (
            resolved.api_key.get_secret_value()
            if api_key is None and resolved.api_key is not None
            else api_key
        )
        key = (raw_key or "").strip() or None
        super().__init__(
            base_url=resolved.base_url,
            settings=resolved,
            unwrapper=DataverseUnwrapper(),
            auth=HeaderAuth(DATAVERSE_KEY_HEADER, key) if key else NoAuth(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @cached_property
    def search(self) -> SearchResource:
        """The search resource client."""
        return SearchResource(self)

    @cached_property
    def dataverses(self) -> DataversesResource:
        """The collection resource client."""
        return DataversesResource(self)

    @cached_property
    def datasets(self) -> DatasetsResource:
        """The dataset resource client."""
        return DatasetsResource(self)

    @cached_property
    def files(self) -> FilesResource:
        """The file resource client."""
        return FilesResource(self)

    @cached_property
    def access(self) -> AccessResource:
        """The download resource client."""
        return AccessResource(self)

    @cached_property
    def info(self) -> InfoResource:
        """The server info resource client."""
        return InfoResource(self)

    @cached_property
    def metrics(self) -> MetricsResource:
        """The metrics resource client."""
        return MetricsResource(self)


__all__ = ["DataverseClient"]
