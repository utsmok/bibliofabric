"""The ClinicalTrials.gov API client.

``ClinicalTrialsClient`` owns settings resolution and the version probe.
``scripts/unasync.py`` generates the sync twin ``ClinicalTrialsSyncClient``
from this module."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient, validate_model
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import ClinicalTrialsSettings
from ..dialect import CTG_API_BASE_URL
from ..models import Version
from ..unwrapper import ClinicalTrialsUnwrapper
from .resources import StatsResource, StudiesResource

logger = logging.getLogger(__name__)


class ClinicalTrialsClient(BaseApiClient):
    """Client for the ClinicalTrials.gov Data API v2.

    The API needs no credentials and its data is United States public
    domain. The client sends ``Accept: application/json`` on every request
    and paces itself at one request every 2 seconds by default, inside the
    API's budget of about 50 requests per minute per IP address. ``mailto``
    sets the contact address in the ``User-Agent``; an explicit argument
    wins over the settings value.
    """

    def __init__(
        self,
        settings: ClinicalTrialsSettings | None = None,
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
        resolved = resolve_settings(settings, ClinicalTrialsSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or CTG_API_BASE_URL,
            settings=resolved,
            unwrapper=ClinicalTrialsUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    async def version(self) -> Version:
        """Return the API version and the data timestamp of the registry."""
        response = await self.request("GET", "version")
        body = self._parse_body(response)
        return validate_model(
            Version, body, request=response.request, response=response
        )

    # --- entity resources -----------------------------------------------

    @cached_property
    def studies(self) -> StudiesResource:
        """The studies resource client."""
        return StudiesResource(self)

    @cached_property
    def stats(self) -> StatsResource:
        """The statistics resource client."""
        return StatsResource(self)


__all__ = ["ClinicalTrialsClient"]
