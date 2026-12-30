"""The OpenAire client for the OpenAIRE Graph and Scholexplorer APIs."""

import functools
import logging
from collections.abc import Mapping
from typing import Any

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.auth import (
    AuthStrategy,
    ClientCredentialsAuth,
    NoAuth,
    RefreshTokenAuth,
)
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings
from bibliofabric.exceptions import ConfigurationError

from ..config import (
    DEFAULT_ANONYMOUS_RPS,
    DEFAULT_AUTHENTICATED_RPS,
    DEFAULT_MAX_CONCURRENCY,
    OpenAireApiVersion,
    OpenAireSettings,
)
from ..unwrapper import OpenAireUnwrapper, ScholixUnwrapper
from .resources import (
    DataSourcesResource,
    OrganizationsResource,
    PersonsResource,
    ProjectsResource,
    ResearchProductsResource,
    ScholixResource,
)

logger = logging.getLogger(__name__)

_V3_PREFIX = "v3/"
"""V3 routes reject ``mailto``; any ``mailto`` parameter is stripped on them."""
_V4_PREFIX = "v4/"
"""Routes under this prefix accept ``mailto``; V3 and Scholix routes reject it."""


def _resolve_auth(settings: OpenAireSettings) -> AuthStrategy:
    """Resolve the auth strategy: refresh token, client credentials, or anonymous."""
    refresh_token = (
        settings.refresh_token.get_secret_value()
        if settings.refresh_token is not None
        else None
    )
    client_secret = (
        settings.client_secret.get_secret_value()
        if settings.client_secret is not None
        else None
    )
    if refresh_token:
        return RefreshTokenAuth(
            settings.token_url,
            refresh_token,
            client_id=settings.client_id or None,
            client_secret=client_secret or None,
            user_agent=settings.effective_user_agent(),
        )
    if settings.client_id and client_secret:
        return ClientCredentialsAuth(
            settings.client_id,
            client_secret,
            settings.token_url,
            user_agent=settings.effective_user_agent(),
        )
    if settings.client_id or client_secret:
        raise ConfigurationError(
            "Both 'client_id' and 'client_secret' must be set "
            "together for OAuth2 client-credentials authentication."
        )
    return NoAuth()


class OpenAireClient(BaseApiClient):
    """Client for the OpenAIRE Graph API (V4) and the Scholexplorer API.

    Entity resources are available as typed attributes; single-entity lookups
    go through the V3 by-id routes because V4 has none. Authentication
    resolves in the constructor: set ``refresh_token`` for OAuth2
    refresh-token access, or set both ``client_id`` and ``client_secret``
    (settings, ``OPENAIRE_CLIENT_ID`` / ``OPENAIRE_CLIENT_SECRET``, or
    ``client_id`` / ``client_secret``) for OAuth2 client-credentials access
    against the Keycloak token endpoint; partial client credentials raise
    :class:`ConfigurationError`, and without credentials the client is
    anonymous. An explicit ``auth_strategy`` always wins.

    The Scholix resource talks to the Scholexplorer host through a second
    internal client that shares settings and credentials but throttles itself
    to one request per second. See the package README and docs for usage
    examples of both the async and the sync variants.
    """

    def __init__(
        self,
        settings: OpenAireSettings | None = None,
        *,
        auth_strategy: AuthStrategy | None = None,
        base_url: str | None = None,
        scholix_base_url: str | None = None,
        mailto: str | None = None,
        client_id: str | None = None,
        client_secret: str | None = None,
        refresh_token: str | None = None,
        api_version: OpenAireApiVersion | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client from settings, resolving credentials immediately.

        ``settings`` defaults to a fresh :class:`OpenAireSettings`, which
        reads ``OPENAIRE_*`` environment variables and ``.env``. Keyword
        overrides (``base_url``, ``scholix_base_url``, ``mailto``,
        ``client_id``, ``client_secret``, ``refresh_token``, ``api_version``,
        ``cache``) take precedence over ``settings``. Pass ``auth_strategy``
        for a custom auth strategy.
        """
        resolved = resolve_settings(
            settings,
            OpenAireSettings,
            base_url=base_url,
            scholix_base_url=scholix_base_url,
            mailto=mailto,
            client_id=client_id,
            client_secret=client_secret,
            refresh_token=refresh_token,
            api_version=api_version,
        )
        strategy = auth_strategy or _resolve_auth(resolved)
        pacing_updates: dict[str, Any] = {}
        if "max_requests_per_second" not in resolved.model_fields_set:
            pacing_updates["max_requests_per_second"] = (
                DEFAULT_ANONYMOUS_RPS
                if isinstance(strategy, NoAuth)
                else DEFAULT_AUTHENTICATED_RPS
            )
        if "max_concurrency" not in resolved.model_fields_set:
            pacing_updates["max_concurrency"] = DEFAULT_MAX_CONCURRENCY
        if pacing_updates:
            resolved = resolved.model_copy(update=pacing_updates)
        super().__init__(
            base_url=resolved.base_url,
            settings=resolved,
            unwrapper=OpenAireUnwrapper(),
            auth=strategy,
            http_client=http_client,
            cache=cache,
        )
        self._scholix_api = BaseApiClient(
            base_url=resolved.scholix_base_url,
            settings=resolved.model_copy(
                update={
                    "max_requests_per_second": resolved.scholix_max_requests_per_second
                }
            ),
            unwrapper=ScholixUnwrapper(),
            auth=strategy,
            cache=cache,
        )
        auth_label = (
            "anonymous" if isinstance(strategy, NoAuth) else type(strategy).__name__
        )
        logger.debug("%s initialized (%s).", type(self).__name__, auth_label)

    async def request(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        json: Any | None = None,
        data: Mapping[str, Any] | None = None,
        content: str | bytes | None = None,
        headers: Mapping[str, str] | None = None,
        timeout: float | httpx.Timeout | None = None,
        retry: bool | None = None,
        follow_redirects: bool | None = None,
    ) -> httpx.Response:
        """Send a request through the core retry pipeline.

        V4 accepts ``mailto`` for polite-pool admission (V3 rejects it), so the
        configured contact address is attached to ``v4/`` requests only and any
        ``mailto`` parameter is stripped on ``v3/`` requests.
        """
        effective_params: Mapping[str, Any] | None = params
        if path.lstrip("/").startswith(_V3_PREFIX) and effective_params is not None:
            if isinstance(effective_params, Mapping):
                if "mailto" in effective_params:
                    effective_params = {
                        key: value
                        for key, value in effective_params.items()
                        if key != "mailto"
                    }
            else:
                qp = httpx.QueryParams(effective_params)
                if "mailto" in qp:
                    effective_params = qp.remove("mailto")
        default = self._default_params(path)
        if default:
            if effective_params is None:
                effective_params = default
            elif isinstance(effective_params, Mapping):
                if "mailto" not in effective_params:
                    effective_params = {
                        "mailto": self._settings.mailto,
                        **effective_params,
                    }
            else:
                qp = httpx.QueryParams(effective_params)
                if "mailto" not in qp:
                    effective_params = qp.set("mailto", self._settings.mailto)
        return await super().request(
            method,
            path,
            params=effective_params,
            json=json,
            data=data,
            content=content,
            headers=headers,
            timeout=timeout,
            retry=retry,
            follow_redirects=follow_redirects,
        )

    def _default_params(self, path: str) -> dict[str, str] | None:
        """Default query parameters for ``path``: the polite-pool ``mailto``.

        V4 routes admit the contact address; V3 routes and the Scholix host
        reject it, so they get none.
        """
        if not path.lstrip("/").startswith(_V4_PREFIX) or not self._settings.mailto:
            return None
        return {"mailto": self._settings.mailto}

    @functools.cached_property
    def research_products(self) -> ResearchProductsResource:
        """Search, iterate, and batch-fetch research products; relations."""
        return ResearchProductsResource(self)

    @functools.cached_property
    def projects(self) -> ProjectsResource:
        """Search and iterate OpenAIRE projects."""
        return ProjectsResource(self)

    @functools.cached_property
    def organizations(self) -> OrganizationsResource:
        """Search and iterate OpenAIRE organizations."""
        return OrganizationsResource(self)

    @functools.cached_property
    def data_sources(self) -> DataSourcesResource:
        """Search and iterate OpenAIRE data sources."""
        return DataSourcesResource(self)

    @functools.cached_property
    def persons(self) -> PersonsResource:
        """Search and iterate OpenAIRE persons."""
        return PersonsResource(self)

    @functools.cached_property
    def scholix(self) -> ScholixResource:
        """Search Scholix links on the Scholexplorer host (V3, V2 for link_provider)."""
        return ScholixResource(self._scholix_api)

    async def aclose(self) -> None:
        """Close both the Graph and the Scholix HTTP clients."""
        try:
            await super().aclose()
        finally:
            await self._scholix_api.aclose()
