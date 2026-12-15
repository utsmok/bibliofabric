"""Async lobid-gnd client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import LobidGndSettings
from ..dialect import LOBIDGND_API_BASE_URL
from ..unwrapper import LobidGndUnwrapper
from .authorities import AuthoritiesResource
from .reconcile import ReconcileResource

logger = logging.getLogger(__name__)


class LobidGndClient(BaseApiClient):
    """Client for the lobid-gnd API.

    The API needs no credentials. The client sends ``Accept:
    application/json`` on every request. lobid asks for a descriptive,
    stable ``User-Agent``; pass ``mailto=`` and the core client builds one
    with your contact address.
    """

    def __init__(
        self,
        settings: LobidGndSettings | None = None,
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
            mailto: Contact address appended to the ``User-Agent``; an
                explicit value overrides the settings ``mailto``.
        """
        resolved = resolve_settings(settings, LobidGndSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or LOBIDGND_API_BASE_URL,
            settings=resolved,
            unwrapper=LobidGndUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @cached_property
    def authorities(self) -> AuthoritiesResource:
        """The authority resource: ``/search`` queries and ``/{id}.json``."""
        return AuthoritiesResource(self)

    @cached_property
    def reconcile(self) -> ReconcileResource:
        """The GND reconciliation service client."""
        return ReconcileResource(self)


__all__ = ["LobidGndClient"]
