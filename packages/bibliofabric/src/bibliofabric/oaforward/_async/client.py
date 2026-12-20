"""Async OA Forward Registry client; single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import OaForwardSettings
from ..dialect import OAFORWARD_BASE_URL
from .resources import AgreementsResource

logger = logging.getLogger(__name__)


class OaForwardClient(BaseApiClient):
    """Client for the public OA Forward Registry of Open Publishing Agreements."""

    def __init__(
        self,
        settings: OaForwardSettings | None = None,
        *,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
        mailto: str | None = None,
    ) -> None:
        """Build the client."""
        resolved = resolve_settings(settings, OaForwardSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or OAFORWARD_BASE_URL,
            settings=resolved,
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        return {"Accept": "text/csv, */*"}

    @cached_property
    def agreements(self) -> AgreementsResource:
        """The OA Forward Registry agreements CSV reads."""
        return AgreementsResource(self)


__all__ = ["OaForwardClient"]
