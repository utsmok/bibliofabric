"""Async JCT client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import JctSettings
from ..dialect import JCT_API_BASE_URL
from .resources import AgreementsResource, SheetsResource

logger = logging.getLogger(__name__)


class JctClient(BaseApiClient):
    """Client for the cOAlition S Journal Checker Tool published data.

    The agreement data is the CC0 Transformative Agreement Index and the
    per-agreement sheets, published as Google Sheets CSVs (see
    https://journalcheckertool.org/transformative-agreements/). The
    requests go to ``docs.google.com`` and follow the ``307`` redirect
    Google answers with, so the client sets ``follow_redirects`` on by
    default and paces itself at one request per second: a full harvest
    reads about 547 sheet URLs. The JSON routes of
    ``api.journalcheckertool.org`` (``/calculate``, ``/ta``, ``/tj``)
    are per-query compliance checks with no route for the index or the
    sheets, so this client sends nothing to that host; the base URL is
    only its home.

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


__all__ = ["JctClient"]
