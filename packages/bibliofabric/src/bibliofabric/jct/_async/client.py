"""Async JCT client; the single source of truth for the sync twin."""

import logging
from functools import cached_property
from typing import Any

import httpx

from bibliofabric import BaseApiClient, ConfigurationError, attached_request
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings
from bibliofabric.exceptions import validate_model

from ..config import JctSettings
from ..dialect import JCT_API_BASE_URL
from ..models import JctCalculation
from .resources import AgreementsResource, SheetsResource

logger = logging.getLogger(__name__)

_ROR_PREFIXES = ("https://ror.org/", "http://ror.org/")
_JSON_HEADERS = {"Accept": "application/json"}


def _normalize_ror(ror: str) -> str:
    cleaned = ror.strip()
    for prefix in _ROR_PREFIXES:
        if cleaned.lower().startswith(prefix):
            return cleaned[len(prefix) :].strip("/")
    return cleaned


class JctClient(BaseApiClient):
    """Client for the cOAlition S Journal Checker Tool API and published data.

    The agreement data is the CC0 Transformative Agreement Index and the
    per-agreement sheets, published as Google Sheets CSVs (see
    https://journalcheckertool.org/transformative-agreements/). Those
    requests go to ``docs.google.com`` and follow the ``307`` redirect
    Google answers with. :meth:`calculate` queries the JSON compliance
    endpoint at ``https://api.journalcheckertool.org/calculate``.

    No credentials exist. Pass ``mailto=`` (or set ``JCT_MAILTO``) so
    the ``User-Agent`` carries a contact address.
    """

    def __init__(
        self,
        settings: JctSettings | None = None,
        *,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
        mailto: str | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            base_url: API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
            mailto: Contact address for the ``User-Agent``; overrides the
                ``mailto`` value of ``settings``.
        """
        resolved = resolve_settings(settings, JctSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or JCT_API_BASE_URL,
            settings=resolved,
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the CSV representation."""
        return {"Accept": "text/csv, */*"}

    @cached_property
    def agreements(self) -> AgreementsResource:
        """The Transformative Agreement Index reads."""
        return AgreementsResource(self)

    @cached_property
    def sheets(self) -> SheetsResource:
        """The per-agreement sheet reads."""
        return SheetsResource(self)

    async def calculate(
        self,
        *,
        issn: str,
        funder: str,
        ror: str | None = None,
    ) -> JctCalculation:
        """Query ``GET /calculate`` for a journal, funder, and optional institution.

        Args:
            issn: Journal ISSN (print or online).
            funder: JCT funder identifier from
                ``https://journalcheckertool.org/funder-ids/`` (for example
                ``netherlandsorganisationforscientificresearchnwo`` or
                ``europeancommissionhorizoneuropeframeworkprogramme``).
            ror: Optional institution ROR id (bare id or ``https://ror.org/`` URL).

        Returns:
            Parsed :class:`JctCalculation` (``extra="allow"`` preserves all
            raw fields from JCT).
        """
        clean_issn = issn.strip()
        clean_funder = funder.strip()
        if not clean_issn:
            raise ConfigurationError("issn must be a non-empty string.")
        if not clean_funder:
            raise ConfigurationError("funder must be a non-empty string.")
        params: dict[str, Any] = {
            "issn": clean_issn,
            "funder": clean_funder,
        }
        if ror is not None:
            clean_ror = _normalize_ror(ror)
            if clean_ror:
                params["ror"] = clean_ror
        response = await self.request(
            "GET",
            "/calculate",
            params=params,
            headers=_JSON_HEADERS,
        )
        body = self._parse_body(response)
        return validate_model(
            JctCalculation,
            body,
            request=attached_request(response),
            response=response,
        )


__all__ = ["JctClient"]
