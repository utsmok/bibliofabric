"""The OpenAlex API clients.

``OpenAlexClient`` owns settings resolution, auth-scheme selection, the
keyless-401 explanation, the daily-budget 429 veto, and the quota header
gate. ``scripts/unasync.py`` generates the sync twin ``OpenAlexSyncClient``
from this module."""

import json as json_module
import logging
from collections.abc import Mapping
from functools import cached_property
from pathlib import Path
from typing import Any, ClassVar
from urllib.parse import quote

import httpx
from pydantic import BaseModel

from bibliofabric import BaseApiClient, validate_model
from bibliofabric.auth import (
    AuthStrategy,
    NoAuth,
    QueryParameterAuth,
    StaticTokenAuth,
)
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings
from bibliofabric.exceptions import AuthError, ConfigurationError

from ..config import AuthScheme, OpenAlexSettings
from ..dialect import (
    AUTOCOMPLETE_ENTITY_TYPES,
    OPENALEX_API_BASE_URL,
    OPENALEX_CONTENT_BASE_URL,
)
from ..models import AutocompleteResult, RateLimitStatus, TextAboutness
from ..unwrapper import OpenAlexUnwrapper
from .authors import AuthorsResource
from .awards import AwardsResource
from .dialect import serialize_filter_params
from .funders import FundersResource
from .institutions import InstitutionsResource
from .keywords import KeywordsResource
from .links import LinksResource
from .locations import LocationsResource
from .publishers import PublishersResource
from .sources import SourcesResource
from .topics import TopicsResource
from .works import WorksResource

logger = logging.getLogger(__name__)

_UNAUTHORIZED = 401
_TOO_MANY_REQUESTS = 429
_VALID_AUTH_SCHEMES = frozenset({"query", "bearer"})


class OpenAlexClient(BaseApiClient):
    """Client for the OpenAlex API.

    Credentials resolve in the constructor: an explicit ``api_key`` argument
    wins, then :class:`OpenAlexSettings` (the ``OPENALEX_API_KEY`` environment
    variable). Without a key the client shares OpenAlex's $0.10/day per-IP
    budget and cannot use cursor paging past the first page; a free key fixes
    both. Usage examples live in the OpenAlex documentation quick start.
    """

    quota_headers: ClassVar[tuple[str, str, str] | None] = (
        "x-ratelimit-limit",
        "x-ratelimit-remaining",
        "x-ratelimit-reset",
    )
    # OpenAlex reports the reset as seconds until UTC midnight, not an epoch.
    quota_reset_epoch: ClassVar[bool] = False

    def __init__(
        self,
        settings: OpenAlexSettings | None = None,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        auth_strategy: AuthStrategy | None = None,
        auth_scheme: AuthScheme | None = None,
        mailto: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            api_key: OpenAlex API key; overrides the settings value. Pass
                ``""`` to force keyless access even when an env key is set.
            base_url: API base URL override (testing).
            auth_strategy: Fully custom auth strategy; takes precedence over
                ``api_key``/``auth_scheme``.
            auth_scheme: ``"query"`` (default, ``?api_key=``) or ``"bearer"``
                (``Authorization: Bearer``); overrides the settings value.
            mailto: Contact address merged into the settings before the
                client is built, so it lands in the ``User-Agent``; overrides
                the settings value.
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved_settings = resolve_settings(settings, OpenAlexSettings, mailto=mailto)
        raw_key = resolved_settings.api_key if api_key is None else api_key
        key = raw_key or None
        scheme = resolved_settings.auth_scheme if auth_scheme is None else auth_scheme
        if auth_strategy is not None:
            auth = auth_strategy
            keyless = isinstance(auth, NoAuth)
        else:
            if scheme not in _VALID_AUTH_SCHEMES:
                raise ConfigurationError(
                    f"auth_scheme must be 'query' or 'bearer', got {scheme!r}."
                )
            auth = self._resolve_auth(key, scheme)
            keyless = not key
        super().__init__(
            base_url=base_url or OPENALEX_API_BASE_URL,
            settings=resolved_settings,
            unwrapper=OpenAlexUnwrapper(),
            auth=auth,
            auth_origins=(OPENALEX_CONTENT_BASE_URL,),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized (keyless=%s).", type(self).__name__, keyless)
        self._keyless = keyless
        # The resolved key, for the helpers that must name it in a request.
        self._api_key = key
        self._rate_headers: dict[str, str] = {}

    @property
    def last_rate_limit_headers(self) -> dict[str, str]:
        """``x-ratelimit-*`` headers captured from the most recent response."""
        return dict(self._rate_headers)

    def _on_response(self, response: httpx.Response) -> None:
        """Capture OpenAlex ``x-ratelimit-*`` headers from the latest response."""
        self._rate_headers = {
            key.lower(): value
            for key, value in response.headers.items()
            if key.lower().startswith("x-ratelimit-")
        }

    @staticmethod
    def _resolve_auth(api_key: str | None, scheme: AuthScheme) -> AuthStrategy:
        """Pick the auth strategy for a key and scheme."""
        if not api_key:
            return NoAuth()
        if scheme == "bearer":
            return StaticTokenAuth(api_key)
        return QueryParameterAuth("api_key", api_key)

    def _rate_class(self, request: httpx.Request) -> str:
        """Route ``search.semantic`` requests to the 1 req/s ``semantic`` class."""
        if "search.semantic" in request.url.params:
            return "semantic"
        return "default"

    async def request(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        json: Any | None = None,
        data: Mapping[str, Any] | None = None,
        content: str | bytes | Path | httpx.AsyncByteStream | None = None,
        headers: Mapping[str, str] | None = None,
        timeout: float | httpx.Timeout | None = None,
        retry: bool | None = None,
        follow_redirects: bool | None = None,
    ) -> httpx.Response:
        """Send a request with retries, mapping keyless 401s to clear errors.

        OpenAlex 401s most often mean cursor paging without an API key; the
        re-raised message says how to fix it (OX-02).
        """
        try:
            return await super().request(
                method,
                path,
                params=params,
                json=json,
                data=data,
                content=content,
                headers=headers,
                timeout=timeout,
                retry=retry,
                follow_redirects=follow_redirects,
            )
        except AuthError as error:
            response = error.response
            if (
                self._keyless
                and response is not None
                and response.status_code == _UNAUTHORIZED
            ):
                raise AuthError(
                    "OpenAlex rejected this request with 401. Keyless access "
                    "cannot use cursor paging past the first page and shares "
                    "a small daily budget per IP address. Get a free API key "
                    "at https://openalex.org/settings/api and set "
                    "OPENALEX_API_KEY (or pass api_key= to "
                    f"{type(self).__name__}).",
                    body=error.body,
                    request=error.request,
                    response=response,
                ) from error
            raise

    def _is_retryable(self, response: httpx.Response) -> bool:
        """Veto retries for 429s whose ``reason`` is ``daily_budget``.

        A daily-budget 429 will not succeed before the UTC midnight reset,
        so retrying only burns the caller's remaining budget (OX-15).
        """
        if response.status_code == _TOO_MANY_REQUESTS:
            try:
                body = response.json()
            except Exception:  # any body parse failure retries normally
                body = None
            if isinstance(body, dict) and body.get("reason") == "daily_budget":
                return False
        return super()._is_retryable(response)

    # --- non-entity endpoints ------------------------------------------

    async def autocomplete(
        self,
        query: str,
        *,
        entity_type: str | None = None,
        filters: BaseModel | Mapping[str, Any] | None = None,
    ) -> list[AutocompleteResult]:
        """Free typeahead/ID resolution; returns up to 10 rows per call.

        ``entity_type`` restricts to one autocomplete route (``"works"``,
        ``"authors"``, ``"institutions"``, ``"sources"``, ``"topics"``,
        ``"keywords"``, ``"concepts"``, ``"publishers"``, or ``"funders"``;
        OpenAlex does not provide ``/autocomplete/awards``). Optional
        ``filters`` narrows candidates using OpenAlex filter syntax. Costs no
        credits.
        """
        if entity_type is not None and entity_type not in AUTOCOMPLETE_ENTITY_TYPES:
            raise ConfigurationError(
                f"entity_type must be one of {sorted(AUTOCOMPLETE_ENTITY_TYPES)}, "
                f"got {entity_type!r}."
            )
        path = "autocomplete" if entity_type is None else f"autocomplete/{entity_type}"
        params: dict[str, str] = {"q": query}
        params.update(serialize_filter_params(filters))
        response = await self.request("GET", path, params=params)
        body = self._parse_body(response)
        rows = body.get("results") if isinstance(body, dict) else None
        return [
            validate_model(
                AutocompleteResult,
                row,
                request=response.request,
                response=response,
            )
            for row in rows or []
        ]

    async def text(self, title: str, abstract: str | None = None) -> TextAboutness:
        """Tag free text with OpenAlex aboutness (``GET /text``).

        ``title`` is required, ``abstract`` optional; together they must
        span 20 to 2000 characters. The answer carries the keywords,
        topics (with ``primary_topic`` first), and scores the classifier
        assigns; scores are confidences from 0 to 1. Each call costs one
        aboutness credit ($0.01) on the account of the API key in use.
        """
        params: dict[str, str] = {"title": title}
        if abstract is not None:
            params["abstract"] = abstract
        response = await self.request("GET", "text", params=params)
        body = self._parse_body(response)
        return validate_model(
            TextAboutness,
            body,
            request=response.request,
            response=response,
        )

    async def rate_limit(self) -> RateLimitStatus:
        """Return the key's remaining daily budget and per-second caps.

        Free, costs no credits; useful as a guard before large jobs.
        """
        response = await self.request("GET", "rate-limit")
        body = self._parse_body(response)
        return validate_model(
            RateLimitStatus,
            body,
            request=response.request,
            response=response,
        )

    async def query_oql(
        self,
        oql: str,
        *,
        page: int | None = None,
        page_size: int | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute an OpenAlex Query Language (OQL) query via ``POST /``.

        Args:
            oql: Plain-English OQL statement (e.g. ``"get works from 2020"``).
            page: Optional 1-based page number.
            page_size: Optional ``per_page`` limit.
            params: Additional query parameters.

        Returns:
            Raw JSON response object containing ``meta``, ``results``, and
            ``group_by`` (``meta.x_query`` carries all three query forms).
        """
        cleaned = oql.strip()
        if not cleaned:
            raise ConfigurationError("oql must be a non-empty query string.")
        query_params: dict[str, Any] = dict(params or {})
        if page is not None:
            query_params["page"] = page
        if page_size is not None:
            query_params["per_page"] = page_size
        response = await self.request(
            "POST",
            "/",
            params=query_params or None,
            json={"oql": cleaned},
        )
        body = self._parse_body(response)
        return body if isinstance(body, dict) else {"raw": body}

    async def query_oqo(
        self,
        oqo: Mapping[str, Any],
        *,
        page: int | None = None,
        page_size: int | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute an OpenAlex Query Object (OQO) query via ``POST /``."""
        if not oqo:
            raise ConfigurationError("oqo must be a non-empty mapping.")
        query_params: dict[str, Any] = dict(params or {})
        if page is not None:
            query_params["page"] = page
        if page_size is not None:
            query_params["per_page"] = page_size
        response = await self.request(
            "POST",
            "/",
            params=query_params or None,
            json={"oqo": dict(oqo)},
        )
        body = self._parse_body(response)
        return body if isinstance(body, dict) else {"raw": body}

    async def translate_oql(self, oql: str) -> dict[str, Any]:
        """Validate and translate an OQL query via ``GET /query/oql/{query}``."""
        cleaned = oql.strip()
        if not cleaned:
            raise ConfigurationError("oql must be a non-empty query string.")
        response = await self.request("GET", f"/query/oql/{quote(cleaned, safe='')}")
        body = self._parse_body(response)
        return body if isinstance(body, dict) else {"raw": body}

    async def translate_oqo(self, oqo: Mapping[str, Any]) -> dict[str, Any]:
        """Validate and translate an OQO query via ``GET /query/oqo/{json}``."""
        if not oqo:
            raise ConfigurationError("oqo must be a non-empty mapping.")
        encoded = quote(json_module.dumps(dict(oqo), separators=(",", ":")), safe="")
        response = await self.request("GET", f"/query/oqo/{encoded}")
        body = self._parse_body(response)
        return body if isinstance(body, dict) else {"raw": body}

    # --- entity resources -----------------------------------------------

    @cached_property
    def works(self) -> WorksResource:
        """The works resource client."""
        return WorksResource(self)

    @cached_property
    def authors(self) -> AuthorsResource:
        """The authors resource client."""
        return AuthorsResource(self)

    @cached_property
    def sources(self) -> SourcesResource:
        """The sources resource client."""
        return SourcesResource(self)

    @cached_property
    def institutions(self) -> InstitutionsResource:
        """The institutions resource client."""
        return InstitutionsResource(self)

    @cached_property
    def topics(self) -> TopicsResource:
        """The topics resource client."""
        return TopicsResource(self)

    @cached_property
    def keywords(self) -> KeywordsResource:
        """The keywords resource client."""
        return KeywordsResource(self)

    @cached_property
    def publishers(self) -> PublishersResource:
        """The publishers resource client."""
        return PublishersResource(self)

    @cached_property
    def funders(self) -> FundersResource:
        """The funders resource client."""
        return FundersResource(self)

    @cached_property
    def awards(self) -> AwardsResource:
        """The awards resource client."""
        return AwardsResource(self)

    @cached_property
    def locations(self) -> LocationsResource:
        """The locations resource client (the per-copy index)."""
        return LocationsResource(self)

    @cached_property
    def links(self) -> LinksResource:
        """The links resource client (typed one-hop work edges)."""
        return LinksResource(self)
