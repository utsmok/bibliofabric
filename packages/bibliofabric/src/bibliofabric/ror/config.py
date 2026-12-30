"""Settings for the ROR API client.

Loaded from environment variables prefixed with ``ROR_`` and a ``.env``
file in the working directory.
"""

from typing import Any

import httpx
from pydantic import Field, model_validator
from pydantic_settings import SettingsConfigDict

from bibliofabric.auth import HeaderAuth
from bibliofabric.config import BaseApiSettings

from .dialect import ROR_ZENODO_HOST, ZENODO_SEARCH_REQUESTS_PER_SECOND

#: ROR's client-id page documents 2,000 requests per 5 minutes (~6.67 req/s)
#: with a ``Client-Id`` header and 50 per 5 minutes (~0.167 req/s) without one.
#: When ``ROR_CLIENT_ID`` (or ``client_id`` on :class:`RorClient`) is set, the
#: header is sent only to the ROR API host, never to the Zenodo data-dump host,
#: and defaults scale up to the registered tier.
ANONYMOUS_MAX_REQUESTS_PER_SECOND = 0.15
ANONYMOUS_MAX_CONCURRENCY = 1
CLIENT_ID_MAX_REQUESTS_PER_SECOND = 6.0
CLIENT_ID_MAX_CONCURRENCY = 5
DEFAULT_MAX_REQUESTS_PER_SECOND = ANONYMOUS_MAX_REQUESTS_PER_SECOND
DEFAULT_MAX_CONCURRENCY = ANONYMOUS_MAX_CONCURRENCY


class _RorClientIdAuth(HeaderAuth):
    """Adds ``Client-Id`` to ROR API requests, skipping the Zenodo dumps host."""

    def __init__(self, client_id: str) -> None:
        super().__init__("Client-Id", client_id)

    async def async_authenticate(self, request: httpx.Request) -> None:
        if request.url.host != ROR_ZENODO_HOST:
            await super().async_authenticate(request)

    def authenticate(self, request: httpx.Request) -> None:
        if request.url.host != ROR_ZENODO_HOST:
            super().authenticate(request)


def _default_rate_limits() -> dict[str, float | None]:
    """Return the per-class request limits: the ``zenodo`` class of the dump helper."""
    return {"zenodo": ZENODO_SEARCH_REQUESTS_PER_SECOND}


class RorSettings(BaseApiSettings):
    """ROR-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``rate_limits``,
    ``user_agent`` and ``mailto`` from :class:`bibliofabric.config.BaseApiSettings`
    and derives ROR pacing defaults from whether ``client_id`` is set:
    0.15 requests per second and concurrency 1 without a ``client_id``
    (under ROR's 50 requests per 5 minutes anonymous limit), or 6.0 requests
    per second and concurrency 5 with one (under ROR's 2,000 requests per
    5 minutes tier). The ``zenodo`` rate class stays at one request every
    2 seconds for the data dump helper, because the anonymous Zenodo search
    accepts 30 requests per minute. An optional ``client_id``
    (``ROR_CLIENT_ID``) is sent as ``Client-Id`` only to the ROR API host.
    """

    model_config = SettingsConfigDict(
        env_prefix="ROR_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    client_id: str | None = Field(default=None, repr=False)
    """Optional ROR ``Client-Id`` header value (sent only to the ROR API host)."""

    cache_ttl: int = Field(default=2592000, gt=0)
    """Cached GET responses stay fresh for 30 days; registry records change slowly."""

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)
    rate_limits: dict[str, float | None] = Field(default_factory=_default_rate_limits)

    uniform_pace_clears_rate_limits = True

    @classmethod
    def _tier_defaults(cls, client_id: str | None) -> tuple[float, int]:
        """Return ``(max_requests_per_second, max_concurrency)`` for ``client_id``."""
        if (client_id or "").strip():
            return CLIENT_ID_MAX_REQUESTS_PER_SECOND, CLIENT_ID_MAX_CONCURRENCY
        return ANONYMOUS_MAX_REQUESTS_PER_SECOND, ANONYMOUS_MAX_CONCURRENCY

    @classmethod
    def rebuilt_with(cls, settings: "RorSettings", **overrides: Any) -> "RorSettings":
        """Rebuild ``settings`` with credential overrides applied.

        Only fields the caller set explicitly survive the rebuild; fields
        the tier validator filled for the previous ``client_id`` state are
        re-derived for the new one.
        """
        old_rps, old_concurrency = cls._tier_defaults(settings.client_id)
        old_rate_limits = _default_rate_limits()
        explicit = {
            key: getattr(settings, key)
            for key in settings.model_fields_set
            if not (
                key == "max_requests_per_second"
                and settings.max_requests_per_second == old_rps
            )
            and not (
                key == "max_concurrency" and settings.max_concurrency == old_concurrency
            )
            and not (key == "rate_limits" and settings.rate_limits == old_rate_limits)
        }
        explicit.update(overrides)
        return cls.model_validate(explicit)

    @model_validator(mode="before")
    @classmethod
    def _fill_tier_defaults(cls, data: Any) -> Any:
        """Derive pacing defaults from whether ``client_id`` is set."""
        if not isinstance(data, dict):
            return data
        data = dict(data)
        raw_client_id = data.get("client_id")
        client_id = raw_client_id if isinstance(raw_client_id, str) else None
        rps, concurrency = cls._tier_defaults(client_id)
        if "max_requests_per_second" not in data:
            data["max_requests_per_second"] = rps
            if "rate_limits" not in data:
                data["rate_limits"] = _default_rate_limits()
        if "max_concurrency" not in data:
            data["max_concurrency"] = concurrency
        return data
