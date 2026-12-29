"""The CORE API v3 client.

``CoreClient`` owns settings resolution, the Bearer-token auth strategy,
and the budget gate that CORE's ``x-ratelimit-*`` headers drive.
``scripts/unasync.py`` generates the sync twin ``CoreSyncClient`` from this
module. The gate follows fetchpdf's CORE quota tracking and its rule that
a 429 is never retried.

Ported from fetchpdf fetchpdf/fetchpdf.py (MIT License, Copyright 2026 Dan Elton).
"""

import logging
from datetime import UTC, datetime
from functools import cached_property

import httpx
from pydantic import SecretStr

from bibliofabric import BaseApiClient
from bibliofabric.auth import AuthStrategy, NoAuth, StaticTokenAuth
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import CORE_API_BASE_URL, CoreSettings
from ..dialect import CORE_DIALECT
from ..unwrapper import CoreUnwrapper
from .data_providers import DataProvidersResource
from .discovery import DiscoveryResource, RecommendationsResource
from .journals import JournalsResource
from .outputs import OutputsResource
from .works import WorksResource

logger = logging.getLogger(__name__)

_TOO_MANY_REQUESTS = 429


def _resolve_auth(token: SecretStr | str | None) -> AuthStrategy:
    """Pick the auth strategy: a Bearer key when one is set, else none."""
    raw = token.get_secret_value() if isinstance(token, SecretStr) else token
    key = (raw or "").strip()
    if key:
        return StaticTokenAuth(key)
    return NoAuth()


def _seconds_until(value: str | None) -> float | None:
    """Return the seconds from now to CORE's ``x-ratelimit-retry-after`` datetime.

    The header is an ISO datetime such as ``2026-12-28T23:28:31+0000``.
    Returns ``None`` when the header is missing or cannot be parsed, so the
    limiter refuses to guess instead of sending into a spent budget.
    """
    if value is None:
        return None
    try:
        reset = datetime.fromisoformat(value.strip())
    except ValueError:
        return None
    if reset.tzinfo is None:
        reset = reset.replace(tzinfo=UTC)
    return (reset - datetime.now(UTC)).total_seconds()


class CoreClient(BaseApiClient):
    """Client for the CORE API v3.

    Requests work without a key at the small unauthenticated quota; set
    ``api_key`` (or the ``CORE_API_KEY`` environment variable) to raise it.
    The key travels as an ``Authorization: Bearer`` header.

    CORE counts requests against a budget and reports it in the
    ``x-ratelimit-*`` headers of every response, which
    :attr:`last_rate_limit_headers` exposes. When a response reports
    nothing left, the client holds its next request until the
    ``x-ratelimit-retry-after`` datetime (the ``quota_exceeded`` and
    ``max_quota_wait`` settings decide between waiting and raising), and
    a 429 is never retried, because the refused request already counted.
    """

    def __init__(
        self,
        settings: CoreSettings | None = None,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        auth_strategy: AuthStrategy | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            api_key: CORE API key; overrides the settings value. Pass ``""``
                to force keyless access even when an env key is set.
            base_url: API base URL override (testing).
            auth_strategy: Fully custom auth strategy; takes precedence over
                ``api_key``.
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(settings, CoreSettings, api_key=api_key)
        super().__init__(
            base_url=base_url or CORE_API_BASE_URL,
            settings=resolved,
            unwrapper=CoreUnwrapper(),
            auth=auth_strategy or _resolve_auth(resolved.api_key),
            http_client=http_client,
            cache=cache,
        )
        self._dialect = CORE_DIALECT
        logger.debug("%s initialized.", type(self).__name__)
        self._rate_headers: dict[str, str] = {}

    @property
    def last_rate_limit_headers(self) -> dict[str, str]:
        """``x-ratelimit-*`` headers captured from the most recent response."""
        return dict(self._rate_headers)

    def _on_response(self, response: httpx.Response) -> None:
        """Capture the budget headers and hold the client when the budget is spent.

        CORE sends the reset as an ISO datetime, which the core quota hook
        cannot read (it expects a number), so this hook feeds the limiter
        itself. CORE has one rate class, ``"default"``.
        """
        self._rate_headers = {
            name: value
            for name, value in response.headers.items()
            if name.lower().startswith("x-ratelimit-")
        }
        remaining_raw = response.headers.get("x-ratelimit-remaining")
        if remaining_raw is None:
            return
        try:
            remaining = float(remaining_raw)
        except ValueError:
            return
        self._limiter.update_quota(
            "default",
            remaining=remaining,
            reset_in=_seconds_until(response.headers.get("x-ratelimit-retry-after")),
        )

    def _is_retryable(self, response: httpx.Response) -> bool:
        """Never retry a 429: the refused request already counted against the budget."""
        return response.status_code != _TOO_MANY_REQUESTS and super()._is_retryable(
            response
        )

    @cached_property
    def works(self) -> WorksResource:
        """Search the works corpus and read single works."""
        return WorksResource(self)

    @cached_property
    def outputs(self) -> OutputsResource:
        """Search the outputs corpus and read single outputs."""
        return OutputsResource(self)

    @cached_property
    def journals(self) -> JournalsResource:
        """Search the journals corpus and read single journals."""
        return JournalsResource(self)

    @cached_property
    def data_providers(self) -> DataProvidersResource:
        """Search the data providers and read their harvest stats."""
        return DataProvidersResource(self)

    @cached_property
    def discovery(self) -> DiscoveryResource:
        """Find full text links for repository deposits."""
        return DiscoveryResource(self)

    @cached_property
    def recommendations(self) -> RecommendationsResource:
        """Ask the recommender for a related record."""
        return RecommendationsResource(self)


__all__ = ["CoreClient"]
