"""Async PANGAEA client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient
from bibliofabric._async.oai import OaiPmhResource
from bibliofabric.auth import HeaderAuth, NoAuth
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import PangaeaSettings
from .resources.datasets import DatasetsResource
from .resources.metadata import MetadataResource

logger = logging.getLogger(__name__)


class PangaeaClient(BaseApiClient):
    """Client for PANGAEA, the Data Publisher for Earth and Environmental Science.

    ``client.datasets`` reads one dataset through its DOI landing on
    ``doi.pangaea.de``: ``get()`` for the JSON-LD record, ``citation()`` in
    three styles, and ``download()`` for a rendition the record lists.
    ``client.metadata`` searches the dataset metadata on
    ``ws.pangaea.de``: ``search()``, ``iterate()``, and ``count()`` over a
    Lucene query. ``client.oai`` harvests the OAI-PMH provider on the same
    host through the shared harvester. No route needs a credential. An
    optional ``token`` (``PANGAEA_TOKEN``) is sent as a bearer token and
    opens the moratorium datasets of that PANGAEA login; ``mailto`` lands
    in the ``User-Agent``.
    """

    def __init__(
        self,
        settings: PangaeaSettings | None = None,
        *,
        base_url: str | None = None,
        search_url: str | None = None,
        oai_endpoint: str | None = None,
        token: str | None = None,
        mailto: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            base_url: Base URL of the DOI landing routes (testing).
            search_url: URL of the search index (testing).
            oai_endpoint: URL of the OAI-PMH provider (testing).
            token: PANGAEA session token; overrides ``PANGAEA_TOKEN``. Pass
                ``""`` to send no token even when the settings carry one.
            mailto: Contact address; overrides the settings value and lands
                in the ``User-Agent``.
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(
            settings,
            PangaeaSettings,
            base_url=base_url,
            search_url=search_url,
            oai_endpoint=oai_endpoint,
            token=token,
            mailto=mailto,
        )
        token_value = (resolved.token or "").strip()
        auth = (
            HeaderAuth("Authorization", f"Bearer {token_value}")
            if token_value
            else NoAuth()
        )
        super().__init__(
            base_url=resolved.base_url,
            settings=resolved,
            auth=auth,
            auth_origins=("https://download.pangaea.de",),
            http_client=http_client,
            cache=cache,
        )
        self._search_url = resolved.search_url
        self._oai_endpoint = resolved.oai_endpoint
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def search_url(self) -> str:
        """The URL of the search index this client searches."""
        return self._search_url

    @property
    def oai_endpoint(self) -> str:
        """The URL of the OAI-PMH provider this client harvests."""
        return self._oai_endpoint

    @cached_property
    def datasets(self) -> DatasetsResource:
        """The datasets: JSON-LD records, citations, and downloads by DOI landing."""
        return DatasetsResource(self)

    @cached_property
    def metadata(self) -> MetadataResource:
        """The search index over the dataset metadata."""
        return MetadataResource(self)

    @cached_property
    def oai(self) -> OaiPmhResource:
        """The OAI-PMH harvester for the PANGAEA provider.

        The provider answers an OAI-PMH error element with HTTP 200, so no
        error status is set. ``pan_md`` is the prefix that carries the
        moratorium end date (``moratoriumUntil``) and the full metadata.
        """
        return OaiPmhResource(self, endpoint=self.oai_endpoint)


__all__ = ["PangaeaClient"]
