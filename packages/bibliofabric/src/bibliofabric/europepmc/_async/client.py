"""Async Europe PMC client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import EuropePmcSettings
from ..unwrapper import EuropePmcUnwrapper
from .annotations import AnnotationsResource
from .articles import ArticlesResource
from .grants import GrantsResource
from .preprints import PreprintsResource
from .profiles import ProfilesResource
from .resources import EUROPEPMC_API_BASE_URL

logger = logging.getLogger(__name__)


class EuropePmcClient(BaseApiClient):
    """Client for the Europe PMC REST web services.

    The API needs no credentials. The client sends ``Accept: application/json``
    on every request; the annotations API and the grants (Grist) API live on
    separate base URLs of the same host and are reachable through their
    resource clients.
    """

    def __init__(
        self,
        settings: EuropePmcSettings | None = None,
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
        resolved = resolve_settings(settings, EuropePmcSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or EUROPEPMC_API_BASE_URL,
            settings=resolved,
            unwrapper=EuropePmcUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @cached_property
    def articles(self) -> ArticlesResource:
        """The article resource: ``/search`` queries and the article routes."""
        return ArticlesResource(self)

    @cached_property
    def grants(self) -> GrantsResource:
        """The grants (Grist) API client."""
        return GrantsResource(self)

    @cached_property
    def profiles(self) -> ProfilesResource:
        """The ``/profile`` and ``/fields`` client."""
        return ProfilesResource(self)

    @cached_property
    def preprints(self) -> PreprintsResource:
        """The preprint-scoped article resource."""
        return PreprintsResource(self)

    @cached_property
    def annotations(self) -> AnnotationsResource:
        """The annotations API client."""
        return AnnotationsResource(self)


__all__ = ["EuropePmcClient"]
