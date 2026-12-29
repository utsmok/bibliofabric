"""Async Science Data Bank client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.auth import NoAuth
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import ScienceDataBankSettings
from .resources.datasets import DatasetsResource

logger = logging.getLogger(__name__)


class ScienceDataBankClient(BaseApiClient):
    """Client for Science Data Bank (scidb.cn), a Chinese data repository.

    ``client.datasets`` resolves a DOI to the dataSetId and version behind
    it (``resolve``), lists the file tree of a dataset version with the
    declared size and md5 of every entry (``files``), and downloads one file
    with its md5 checked (``download``). No host needs a credential. The DOI
    is read from DataCite, because the repository has no public route from a
    DOI to its dataset.
    """

    def __init__(
        self,
        settings: ScienceDataBankSettings | None = None,
        *,
        base_url: str | None = None,
        download_base_url: str | None = None,
        mailto: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            base_url: Listing host override (testing).
            download_base_url: Download host override (testing).
            mailto: Contact address; overrides the settings value and lands
                in the ``User-Agent``.
            http_client: Optional pre-configured ``httpx.AsyncClient`` (the
                caller retains ownership and closes it).
            cache: Optional ``ResponseCache``; a passed cache stays
                caller-owned (the client closes only caches it built itself).
        """
        resolved = resolve_settings(
            settings,
            ScienceDataBankSettings,
            base_url=base_url,
            download_base_url=download_base_url,
            mailto=mailto,
        )
        super().__init__(
            base_url=resolved.base_url,
            settings=resolved,
            auth=NoAuth(),
            http_client=http_client,
            cache=cache,
        )
        self._download_base_url = resolved.download_base_url.rstrip("/")
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def download_base_url(self) -> str:
        """The base URL of single-file downloads."""
        return self._download_base_url

    @cached_property
    def datasets(self) -> DatasetsResource:
        """The datasets: resolve a DOI, list files, download one."""
        return DatasetsResource(self, self.download_base_url)


__all__ = ["ScienceDataBankClient"]
