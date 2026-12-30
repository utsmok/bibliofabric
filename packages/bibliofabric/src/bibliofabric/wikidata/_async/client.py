"""Async Wikidata client; the single source of truth for the sync twin."""

import logging
from collections.abc import AsyncGenerator
from functools import cached_property
from typing import override

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import WikidataSettings
from ..dialect import ACTION_API_BASE_URL, SPARQL_BASE_URL
from ..unwrapper import TRANSIENT_ERROR_CODES, WikidataUnwrapper
from .claims import ClaimsResource
from .entities import EntitiesResource
from .entity_data import EntityDataResource
from .lexemes import LexemesResource
from .rest_items import ItemsResource, PropertiesResource
from .sitelinks import SitelinksResource
from .sparql import SparqlResource
from .statements import StatementsResource
from .utilities import UtilitiesResource

logger = logging.getLogger(__name__)


def _is_transient(response: httpx.Response) -> bool:
    """Return whether MediaWiki marked ``response`` as a transient failure."""
    return response.headers.get("MediaWiki-API-Error") in TRANSIENT_ERROR_CODES


class _WikidataQueryClient(BaseApiClient):
    """Client for the SPARQL query service host (``query.wikidata.org``).

    The main :class:`WikidataClient` builds one instance of this class for
    its ``sparql`` resource. The instance shares the settings object with the
    main client and runs its requests in the ``sparql`` rate class of the
    main client's limiter, so the two hosts together stay inside the pace the
    settings describe.
    """

    def __init__(
        self,
        settings: WikidataSettings | None = None,
        *,
        base_url: str | None = None,
        limiter: object | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the query client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            base_url: SPARQL host override; ``None`` uses
                ``SPARQL_BASE_URL`` (``query.wikidata.org``). Pass
                ``SPARQL_SCHOLARLY_BASE_URL`` for the scholarly endpoint.
            limiter: The main client's limiter to share (internal wiring;
                ``None`` builds one from ``settings``).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (the
                caller retains ownership and closes it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned.
        """
        super().__init__(
            base_url=base_url or SPARQL_BASE_URL,
            settings=resolve_settings(settings, WikidataSettings),
            unwrapper=WikidataUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        if limiter is not None:
            self._limiter = limiter
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the SPARQL JSON representation."""
        return {"Accept": "application/sparql-results+json"}

    @override
    def _rate_class(self, request: httpx.Request) -> str:
        """Route every request through the ``sparql`` rate class."""
        return "sparql"


class WikidataClient(BaseApiClient):
    """Client for Wikidata: the Action API, the Wikibase REST API, and SPARQL.

    The API needs no credentials, but all three services ask for a
    descriptive ``User-Agent`` with contact information; the client builds it
    from the settings. ``www.wikidata.org`` serves both the Action API
    (``w/api.php``) and the Wikibase REST API (``w/rest.php/wikibase/v1``),
    so one client covers them. SPARQL lives on ``query.wikidata.org`` and is
    reached through ``client.sparql``; pass ``sparql_base_url`` to send
    queries to the scholarly endpoint (``query-scholarly.wikidata.org``)
    instead, which serves the scholarly articles corpus since the
    2025-05-09 WDQS graph split.
    """

    def __init__(
        self,
        settings: WikidataSettings | None = None,
        *,
        base_url: str | None = None,
        sparql_base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
        mailto: str | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            base_url: API base URL override (testing).
            sparql_base_url: SPARQL host override; ``None`` uses
                ``SPARQL_BASE_URL`` (``query.wikidata.org``). Pass
                ``SPARQL_SCHOLARLY_BASE_URL`` for the scholarly endpoint.
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
            mailto: Contact address appended to the ``User-Agent``; an
                explicit value overrides the settings ``mailto``.
        """
        resolved = resolve_settings(settings, WikidataSettings, mailto=mailto)
        self._own_settings = resolved
        self._sparql_base_url = sparql_base_url
        self._wikidata_unwrapper = WikidataUnwrapper()
        super().__init__(
            base_url=base_url or ACTION_API_BASE_URL,
            settings=resolved,
            unwrapper=self._wikidata_unwrapper,
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @override
    async def _map_attempt(
        self,
        request: httpx.Request,
        response: httpx.Response,
        *,
        streaming: bool,
        refresh_auth: bool,
    ) -> AsyncGenerator[tuple[httpx.Response, bool]]:
        """Raise :class:`RateLimitError` on HTTP 200 transient MediaWiki errors.

        MediaWiki reports overload and pacing errors with HTTP 200 and names
        the code in the ``MediaWiki-API-Error`` header. Raising inside the
        attempt lets :meth:`request` retry with backoff and ``Retry-After``.
        The check runs after the base mapping, so response listeners see the
        error response too.
        """
        async for item in super()._map_attempt(
            request, response, streaming=streaming, refresh_auth=refresh_auth
        ):
            if _is_transient(response):
                self._wikidata_unwrapper._raise_errors(
                    response.json(), response=response
                )
            yield item

    @override
    def _is_retryable(self, response: httpx.Response) -> bool:
        """Retry standard retryable statuses and HTTP 200 transient errors."""
        return super()._is_retryable(response) or _is_transient(response)

    @cached_property
    def _query_client(self) -> _WikidataQueryClient:
        """The second-host SPARQL client, sharing settings and limiter."""
        return _WikidataQueryClient(
            settings=self._own_settings,
            base_url=self._sparql_base_url,
            limiter=self._limiter,
            cache=self._cache,
        )

    @cached_property
    def sparql(self) -> SparqlResource:
        """The SPARQL query service; aim it at the scholarly endpoint with
        the ``sparql_base_url`` constructor argument."""
        return SparqlResource(self._query_client)

    @cached_property
    def entities(self) -> EntitiesResource:
        """The ``wbgetentities`` and ``wbsearchentities`` resources."""
        return EntitiesResource(self)

    @cached_property
    def claims(self) -> ClaimsResource:
        """The ``wbgetclaims`` resource."""
        return ClaimsResource(self)

    @cached_property
    def sitelinks(self) -> SitelinksResource:
        """The ``wbgetentities`` site link resource."""
        return SitelinksResource(self)

    @cached_property
    def items(self) -> ItemsResource:
        """The Wikibase REST item routes."""
        return ItemsResource(self)

    @cached_property
    def properties(self) -> PropertiesResource:
        """The Wikibase REST property routes."""
        return PropertiesResource(self)

    @cached_property
    def statements(self) -> StatementsResource:
        """The Wikibase REST statement routes."""
        return StatementsResource(self)

    @cached_property
    def entity_data(self) -> EntityDataResource:
        """The ``Special:EntityData`` routes (full entity per format)."""
        return EntityDataResource(self)

    @cached_property
    def lexemes(self) -> LexemesResource:
        """The WikibaseLexeme REST read routes."""
        return LexemesResource(self)

    @cached_property
    def utilities(self) -> UtilitiesResource:
        """The Action API utility read modules (badges, format, parse,
        suggestions, constraints)."""
        return UtilitiesResource(self)

    @override
    async def aclose(self) -> None:
        """Close the HTTP clients of both hosts when owned.

        The query client closes in ``finally`` so a failure on one host
        still closes the other.
        """
        query_client = self.__dict__.get("_query_client")
        try:
            await super().aclose()
        finally:
            if query_client is not None:
                await query_client.aclose()


__all__ = ["WikidataClient", "_WikidataQueryClient"]
