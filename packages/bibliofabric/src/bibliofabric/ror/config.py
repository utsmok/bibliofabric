"""Settings for the ROR API client.

Loaded from environment variables prefixed with ``ROR_`` and a ``.env``
file in the working directory.
"""

from typing import Self

import httpx
from pydantic import Field, model_validator
from pydantic_settings import SettingsConfigDict

from bibliofabric.auth import HeaderAuth
from bibliofabric.config import BaseApiSettings

from .dialect import ROR_ZENODO_HOST, ZENODO_SEARCH_REQUESTS_PER_SECOND

#: ROR's client-id page documents 50 requests per 5 minutes (~0.167 req/s)
#: without a ``Client-Id`` header and 2,000 per 5 minutes (~6.67 req/s) with
#: one. When ``ROR_CLIENT_ID`` (or ``client_id`` on :class:`RorClient`) is set,
#: the header is sent only to the ROR API host, never to the Zenodo data-dump
#: host, and the default pace rises to the identified tier. Both paces stay
#: just under their documented budgets.
DEFAULT_MAX_REQUESTS_PER_SECOND = 0.15
IDENTIFIED_MAX_REQUESTS_PER_SECOND = 6.0
DEFAULT_MAX_CONCURRENCY = 1
IDENTIFIED_MAX_CONCURRENCY = 5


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
    and sets ROR defaults: 0.15 requests per second and concurrency 1
    anonymously (staying under the documented 50 requests per 5 minutes cap),
    rising to 6 requests per second and concurrency 5 when ``client_id``
    (``ROR_CLIENT_ID``) is configured (under the 2,000 requests per 5 minutes
    tier), plus a ``zenodo`` class at one request every 2 seconds for the data
    dump helper on both tiers, because the anonymous Zenodo search accepts 30
    requests per minute. The API needs no credentials; an optional
    ``client_id`` (``ROR_CLIENT_ID``) is sent as ``Client-Id`` only to the ROR
    API host.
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

    @model_validator(mode="after")
    def _raise_pace_when_identified(self) -> Self:
        """Use the identified tier when ``client_id`` is configured."""
        if self.client_id and self.client_id.strip():
            # object.__setattr__ keeps these fields "unset", so the
            # ``zenodo`` rate limit stays intact and a constructor override
            # of ``client_id`` derives the tier again.
            if "max_requests_per_second" not in self.model_fields_set:
                object.__setattr__(
                    self, "max_requests_per_second", IDENTIFIED_MAX_REQUESTS_PER_SECOND
                )
            if "max_concurrency" not in self.model_fields_set:
                object.__setattr__(self, "max_concurrency", IDENTIFIED_MAX_CONCURRENCY)
        return self
