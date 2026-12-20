"""Async Gateway to Research client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import UkriGtrSettings
from ..v3unwrapper import GtrV3Unwrapper
from .v3 import GtrV3

logger = logging.getLogger(__name__)

#: Default base URL of the UKRI Gateway to Research GTR-3 API.
UKRIGTR_API_BASE_URL = "https://gtr.ukri.org/api/v3"


class UkriGtrClient(BaseApiClient):
    """Client for the UKRI Gateway to Research GTR-3 API.

    The API needs no credentials and is exposed under ``client.v3``
    (``awards``, ``persons``, ``organisations``, ``outcomes``, and
    ``metadata()``) against ``https://gtr.ukri.org/api/v3``. The client
    sends ``Accept: application/json`` on every request.
    """

    def __init__(
        self,
        settings: UkriGtrSettings | None = None,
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
        resolved = resolve_settings(settings, UkriGtrSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or UKRIGTR_API_BASE_URL,
            settings=resolved,
            unwrapper=GtrV3Unwrapper(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: JSON representation."""
        return {"Accept": "application/json"}

    @cached_property
    def v3(self) -> GtrV3:
        """The GTR-3 API namespace: ``awards``, ``persons``, ``organisations``,
        ``outcomes``, and ``metadata()``, against ``https://gtr.ukri.org/api/v3``."""
        return GtrV3(self)


__all__ = ["UKRIGTR_API_BASE_URL", "UkriGtrClient"]
