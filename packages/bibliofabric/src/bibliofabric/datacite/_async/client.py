"""Async DataCite REST API client; the single source of truth for the sync twin."""

import logging
import warnings
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings
from bibliofabric.unwrap import JsonApiUnwrapper

from ..config import DataCiteSettings
from ..dialect import DATACITE_API_BASE_URL, DATACITE_HEARTBEAT_PATH
from .dois import ActivitiesResource, DoisResource
from .events import EventsResource
from .graphql import GRAPHQL_DEPRECATION_MESSAGE, GraphqlResource
from .registry import (
    ClientPrefixesResource,
    ClientsResource,
    PrefixesResource,
    ProviderPrefixesResource,
    ProvidersResource,
    RepositoriesResource,
)

logger = logging.getLogger(__name__)


class DataCiteClient(BaseApiClient):
    """Client for the DataCite REST API.

    Public reads need no credentials. The client sends
    ``Accept: application/vnd.api+json`` on every request and paces itself
    at the anonymous limit documented by DataCite (500 requests per 5
    minutes) by default.
    """

    def __init__(
        self,
        settings: DataCiteSettings | None = None,
        *,
        mailto: str | None = None,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            mailto: Contact address for the ``User-Agent``; overrides the
                ``mailto`` value of ``settings``.
            base_url: API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(settings, DataCiteSettings)
        if mailto is not None and mailto != resolved.mailto:
            resolved = DataCiteSettings.rebuilt_with(resolved, mailto=mailto)
        super().__init__(
            base_url=base_url or DATACITE_API_BASE_URL,
            settings=resolved,
            unwrapper=JsonApiUnwrapper(cursor_param="page[cursor]"),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON:API representation."""
        return {"Accept": "application/vnd.api+json"}

    @cached_property
    def dois(self) -> DoisResource:
        """The DOIs resource client."""
        return DoisResource(self)

    @cached_property
    def activities(self) -> ActivitiesResource:
        """The global activities resource client."""
        return ActivitiesResource(self)

    @cached_property
    def clients(self) -> ClientsResource:
        """The repository accounts resource client."""
        return ClientsResource(self)

    @cached_property
    def client_prefixes(self) -> ClientPrefixesResource:
        """The client prefix assignments resource client."""
        return ClientPrefixesResource(self)

    @cached_property
    def providers(self) -> ProvidersResource:
        """The DataCite members resource client."""
        return ProvidersResource(self)

    @cached_property
    def provider_prefixes(self) -> ProviderPrefixesResource:
        """The provider prefix assignments resource client."""
        return ProviderPrefixesResource(self)

    @cached_property
    def repositories(self) -> RepositoriesResource:
        """The re3data/OpenDOAR repository view resource client."""
        return RepositoriesResource(self)

    @cached_property
    def prefixes(self) -> PrefixesResource:
        """The DOI prefixes resource client."""
        return PrefixesResource(self)

    @cached_property
    def events(self) -> EventsResource:
        """The citation events resource client."""
        return EventsResource(self)

    @cached_property
    def graphql(self) -> GraphqlResource:
        """The public GraphQL API client (deprecated; retires July 2027)."""
        warnings.warn(
            GRAPHQL_DEPRECATION_MESSAGE,
            DeprecationWarning,
            stacklevel=3,
        )
        return GraphqlResource(self)

    async def heartbeat(self) -> bool:
        """Return ``True`` when the API answers ``GET /heartbeat`` with ``OK``.

        The route needs no credentials and answers a plain ``OK``. An error
        status raises, as with every request.
        """
        response = await self.request("GET", DATACITE_HEARTBEAT_PATH)
        return response.text.strip() == "OK"


__all__ = ["DataCiteClient"]
