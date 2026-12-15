"""Async DOAB client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient
from bibliofabric._async.oai import OaiPmhResource
from bibliofabric.auth import NoAuth
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings
from bibliofabric.dspace import DspaceUnwrapper

from ..config import DoabSettings
from ..dialect import DOAB_DIALECT, DOAB_OAI_PATH, DOAB_REST_BASE_URL
from .resources import WorksResource

logger = logging.getLogger(__name__)


class DoabClient(BaseApiClient):
    """Client for the DOAB REST API and its OAI-PMH endpoint.

    Public reads need no credentials. DOAB gates the REST API by source
    address: many datacenter networks answer ``403 Your address is not
    allowed to access this API``. The DOAB REST API guides mention an
    ``apikey`` parameter for allowed callers; pass ``apikey=`` (or set
    ``DOAB_APIKEY``) to send it as a query parameter with every REST
    request. The OAI-PMH endpoint on the same host answers without a key.

    Example:
        ```python
        async with DoabClient() as doab:
            page = await doab.works.search("open access monographs")
        ```
    """

    def __init__(
        self,
        settings: DoabSettings | None = None,
        *,
        apikey: str | None = None,
        mailto: str | None = None,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            apikey: API key for the REST search; overrides the settings
                value. Pass ``""`` to force keyless access even when the
                settings carry a key.
            mailto: Contact address; overrides the settings value and lands
                in the ``User-Agent``.
            base_url: API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(settings, DoabSettings, mailto=mailto)
        raw_key = resolved.apikey if apikey is None else apikey
        key = (raw_key or "").strip() or None
        if apikey is not None:
            resolved = resolved.model_copy(update={"apikey": key})
        super().__init__(
            base_url=base_url or DOAB_REST_BASE_URL,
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
        return WorksResource(self, dialect=DOAB_DIALECT)

    @cached_property
    def oai(self) -> OaiPmhResource:
        """The OAI-PMH harvester for ``https://directory.doabooks.org/oai/request``."""
        endpoint = str(httpx.URL(self.base_url).copy_with(path=DOAB_OAI_PATH))
        return OaiPmhResource(self, endpoint=endpoint)


__all__ = ["DoabClient"]
