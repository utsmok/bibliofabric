"""Async ChemRxiv client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import APIError, BaseApiClient
from bibliofabric._async.oai import OaiPmhResource
from bibliofabric.config import resolve_settings

from ..config import ChemRxivSettings
from ..dialect import CHEMRXIV_API_BASE_URL
from ..unwrapper import ChemRxivUnwrapper
from .resources import (
    CategoriesResource,
    ItemsResource,
    LicensesResource,
    SubjectsResource,
)

logger = logging.getLogger(__name__)


class ChemRxivClient(BaseApiClient):
    """Client for the ChemRxiv public API (``chemrxiv.org``).

    The API needs no credentials. The client paces itself at one request
    per second over one connection. It wraps the JSON routes of the
    published ChemRxiv API and mounts the OAI-PMH 2.0 harvester of the same
    host as ``client.oai``.
    """

    def __init__(
        self,
        settings: ChemRxivSettings | None = None,
        *,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        mailto: str | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            base_url: API base URL override; the chemrxiv.org API is retired,
                so point it at a live Engage instance to read records.
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            mailto: Contact address for the ``User-Agent``; overrides the
                ``mailto`` value of ``settings``.
        """
        resolved = resolve_settings(
            settings, ChemRxivSettings, base_url=base_url, mailto=mailto
        )
        super().__init__(
            base_url=resolved.base_url or CHEMRXIV_API_BASE_URL,
            settings=resolved,
            unwrapper=ChemRxivUnwrapper(),
            http_client=http_client,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @cached_property
    def items(self) -> ItemsResource:
        """Preprint records: search, by id, and by DOI."""
        return ItemsResource(self)

    @cached_property
    def categories(self) -> CategoriesResource:
        """The subject categories of the archive."""
        return CategoriesResource(self)

    @cached_property
    def subjects(self) -> SubjectsResource:
        """The top-level subjects of the archive."""
        return SubjectsResource(self)

    @cached_property
    def licenses(self) -> LicensesResource:
        """The licenses items are posted under."""
        return LicensesResource(self)

    @cached_property
    def oai(self) -> OaiPmhResource:
        """The OAI-PMH 2.0 harvester of the same host.

        The endpoint serves Dublin Core (``oai_dc``) over the public
        metadata; see the ``bibliofabric`` OAI-PMH guide for the harvest
        calls. OAI errors answer HTTP 400 with a JSON body, so the
        harvester runs with ``error_status=None`` and a rejected verb or
        metadata prefix raises ``APIError``.
        """
        return OaiPmhResource(self, endpoint=f"{self.base_url.rstrip('/')}/oai")

    async def api_version(self) -> str:
        """Return the API version string the ``/version`` route reports."""
        response = await self.request("GET", "version")
        body = self._parse_body(response)
        version = body.get("version") if isinstance(body, dict) else None
        if not isinstance(version, str):
            raise APIError(
                "The ChemRxiv /version route answered without a version string.",
                body=body,
                request=response.request,
                response=response,
            )
        return version


__all__ = ["ChemRxivClient"]
