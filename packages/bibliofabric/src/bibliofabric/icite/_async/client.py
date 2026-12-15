"""Async NIH iCite client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import ICiteSettings
from ..dialect import ICITE_API_BASE_URL
from ..unwrapper import ICiteUnwrapper
from .pubs import PubsResource

logger = logging.getLogger(__name__)


class ICiteClient(BaseApiClient):
    """Client for the NIH iCite API.

    The API needs no credentials and covers PubMed records of biomedicine
    only. The client sends ``Accept: application/json`` on every request;
    the API also speaks CSV, and the explicit header pins the JSON
    representation. ``mailto`` sets the contact address in the
    ``User-Agent``; an explicit argument wins over the settings value.
    """

    def __init__(
        self,
        settings: ICiteSettings | None = None,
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
        resolved = resolve_settings(settings, ICiteSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or ICITE_API_BASE_URL,
            settings=resolved,
            unwrapper=ICiteUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @cached_property
    def pubs(self) -> PubsResource:
        """The publications resource client."""
        return PubsResource(self)


__all__ = ["ICiteClient"]
