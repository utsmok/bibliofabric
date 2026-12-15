"""Async GLEIF API client; the single source of truth for the sync twin."""

import logging
from collections.abc import Mapping
from functools import cached_property
from typing import Any, override

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings
from bibliofabric.exceptions import ConfigurationError
from bibliofabric.filters import serialize_filter_params

from ..config import GleifSettings
from ..dialect import (
    GLEIF_API_BASE_URL,
    GLEIF_EXPORT_BASE_URL,
    GLEIF_EXPORT_FORMATS,
)
from ..filters import LeiRecordFilters
from ..unwrapper import GleifUnwrapper
from .completions import AutocompletionsResource, FuzzyCompletionsResource
from .records import LeiRecordsResource
from .registry import (
    CountriesResource,
    EntityLegalFormsResource,
    FieldsResource,
    JurisdictionsResource,
    LeiIssuersResource,
    OfficialOrganizationalRolesResource,
    RegionsResource,
    RegistrationAgentsResource,
    RegistrationAuthoritiesResource,
    VleiIssuersResource,
)

logger = logging.getLogger(__name__)


class GleifClient(BaseApiClient):
    """Client for the GLEIF API.

    The API needs no credentials. The client sends
    ``Accept: application/vnd.api+json`` on every request and paces itself
    below the documented limit of 60 requests per minute.
    """

    def __init__(
        self,
        settings: GleifSettings | None = None,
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
        resolved = resolve_settings(settings, GleifSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or GLEIF_API_BASE_URL,
            settings=resolved,
            unwrapper=GleifUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    @override
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON:API representation."""
        return {"Accept": "application/vnd.api+json"}

    @cached_property
    def lei_records(self) -> LeiRecordsResource:
        """The LEI records resource client, with the corporate-tree helpers."""
        return LeiRecordsResource(self)

    @cached_property
    def fuzzy_completions(self) -> FuzzyCompletionsResource:
        """The fuzzy matching endpoint."""
        return FuzzyCompletionsResource(self)

    @cached_property
    def autocompletions(self) -> AutocompletionsResource:
        """The autocompletion endpoint."""
        return AutocompletionsResource(self)

    @cached_property
    def fields(self) -> FieldsResource:
        """The LEI data field metadata."""
        return FieldsResource(self)

    @cached_property
    def lei_issuers(self) -> LeiIssuersResource:
        """The LEI issuing organizations."""
        return LeiIssuersResource(self)

    @cached_property
    def vlei_issuers(self) -> VleiIssuersResource:
        """The vLEI verifiers."""
        return VleiIssuersResource(self)

    @cached_property
    def countries(self) -> CountriesResource:
        """The ISO 3166 country codes."""
        return CountriesResource(self)

    @cached_property
    def regions(self) -> RegionsResource:
        """The ISO 3166 subdivision codes."""
        return RegionsResource(self)

    @cached_property
    def jurisdictions(self) -> JurisdictionsResource:
        """The GLEIF-accepted legal jurisdictions."""
        return JurisdictionsResource(self)

    @cached_property
    def entity_legal_forms(self) -> EntityLegalFormsResource:
        """The EFLF legal form codes."""
        return EntityLegalFormsResource(self)

    @cached_property
    def official_organizational_roles(self) -> OfficialOrganizationalRolesResource:
        """The official organizational role codes."""
        return OfficialOrganizationalRolesResource(self)

    @cached_property
    def registration_authorities(self) -> RegistrationAuthoritiesResource:
        """The GLEIF registration authority codes."""
        return RegistrationAuthoritiesResource(self)

    @cached_property
    def registration_agents(self) -> RegistrationAgentsResource:
        """The registration agents."""
        return RegistrationAgentsResource(self)

    async def export_lei_records(
        self,
        export_format: str = "csv",
        filters: LeiRecordFilters | Mapping[str, Any] | None = None,
        *,
        sort: str | None = None,
    ) -> bytes:
        """Export the current result of an LEI record query as one file.

        Args:
            export_format: ``"csv"``, ``"xlsx"``, or ``"json"``.
            filters: The same filter criteria ``lei_records.search()`` takes;
                see :class:`bibliofabric.gleif.LeiRecordFilters`.
            sort: Sort key as in ``search()``.

        Returns:
            The raw file bytes. The service caps one export at 5000
            records; narrow the query with ``filters``.

        Raises:
            ConfigurationError: ``export_format`` is not one of the three
                formats.
        """
        fmt = export_format.lower()
        if fmt not in GLEIF_EXPORT_FORMATS:
            raise ConfigurationError(
                f"export_format must be one of {sorted(GLEIF_EXPORT_FORMATS)}, "
                f"got {export_format!r}."
            )
        params = serialize_filter_params(filters)
        query = {f"filter[{key}]": value for key, value in params.items()}
        if sort is not None:
            query["sort"] = sort
        response = await self.request(
            "GET",
            f"{GLEIF_EXPORT_BASE_URL}/lei-records.{fmt}",
            params=query or None,
            headers={"Accept": "*/*"},
        )
        return response.content


__all__ = ["GleifClient"]
