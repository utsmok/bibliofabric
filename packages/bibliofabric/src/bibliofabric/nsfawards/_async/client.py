"""Async NSF Award Search client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient, NoAuth
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import NsfAwardsSettings
from ..dialect import NSFAWARDS_API_BASE_URL
from ..unwrapper import NsfAwardsUnwrapper
from .awards import AwardsResource
from .exports import ExportsResource
from .lookups import LookupsResource

logger = logging.getLogger(__name__)


class NsfAwardsClient(BaseApiClient):
    """Client for the NSF Award Search APIs.

    The v1 award routes and the v2 lookup routes share one base URL and
    need no credentials. The client sends ``Accept: application/json`` on
    every request.
    """

    def __init__(
        self,
        settings: NsfAwardsSettings | None = None,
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
        resolved = resolve_settings(settings, NsfAwardsSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or NSFAWARDS_API_BASE_URL,
            settings=resolved,
            unwrapper=NsfAwardsUnwrapper(),
            auth=NoAuth(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @cached_property
    def awards(self) -> AwardsResource:
        """The award resource: search, by-id, project outcomes, facets."""
        return AwardsResource(self)

    @cached_property
    def lookups(self) -> LookupsResource:
        """The v2 lookup resource: vocabularies and record searches."""
        return LookupsResource(self)

    @cached_property
    def exports(self) -> ExportsResource:
        """The fiscal-year export files of the award search site."""
        return ExportsResource(self)


__all__ = ["NsfAwardsClient"]
