"""Async OAPEN client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient
from bibliofabric._async.oai import OaiPmhResource
from bibliofabric.auth import NoAuth
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings
from bibliofabric.dspace import DspaceUnwrapper

from ..config import OapenSettings
from ..dialect import OAPEN_DIALECT, OAPEN_OAI_PATH, OAPEN_REST_BASE_URL
from .resources import WorksResource

logger = logging.getLogger(__name__)


class OapenClient(BaseApiClient):
    """Client for the OAPEN Library REST API and its OAI-PMH endpoint.

    Public reads need no credentials. The OAPEN Library gates its REST API
    by source address (datacenter addresses answer ``403 Your address is
    not allowed to access this API``); the OAI-PMH endpoint on the same
    host answers without a key. The library also distributes the catalogs
    of Big Ten Open Books and other collection partners, so one client
    covers several projects' books.

    Example:
        ```python
        async with OapenClient() as oapen:
            page = await oapen.works.search("climate")
        ```
    """

    def __init__(
        self,
        settings: OapenSettings | None = None,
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
        resolved = resolve_settings(settings, OapenSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or OAPEN_REST_BASE_URL,
            settings=resolved,
            unwrapper=DspaceUnwrapper(),
            auth=NoAuth(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @cached_property
    def works(self) -> WorksResource:
        """The works resource client: search, items, handles."""
        return WorksResource(self, dialect=OAPEN_DIALECT)

    @cached_property
    def oai(self) -> OaiPmhResource:
        """The OAI-PMH harvester for ``https://library.oapen.org/oai/request``."""
        endpoint = str(httpx.URL(self.base_url).copy_with(path=OAPEN_OAI_PATH))
        return OaiPmhResource(self, endpoint=endpoint)


__all__ = ["OapenClient"]
