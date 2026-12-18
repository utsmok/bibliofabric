"""Settings for the OpenAlex API client.

Loaded from environment variables prefixed with ``OPENALEX_`` and a ``.env``
file in the working directory.
"""

from typing import Literal

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: OpenAlex per-client request budget: 10-50 req/s by plan with lower caps for
#: boolean-heavy searches and semantic search; the safe general pace is 10.
DEFAULT_MAX_REQUESTS_PER_SECOND = 10.0
DEFAULT_MAX_CONCURRENCY = 5
#: OpenAlex caps ``search.semantic`` at 1 request/second on all plans.
DEFAULT_SEMANTIC_REQUESTS_PER_SECOND = 1.0

AuthScheme = Literal["query", "bearer"]
"""How the API key is sent: ``query`` (``?api_key=...``, the default) or
``bearer`` (``Authorization: Bearer ...``, required for collections writes)."""


def _default_rate_limits() -> dict[str, float | None]:
    """Return OpenAlex's default per-class request limits."""
    return {"semantic": DEFAULT_SEMANTIC_REQUESTS_PER_SECOND}


class OpenAlexSettings(BaseApiSettings):
    """OpenAlex-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``rate_limits``,
    ``user_agent`` and ``mailto`` from :class:`bibliofabric.config.BaseApiSettings`
    and sets OpenAlex defaults (10 req/s, concurrency 5, semantic search 1 req/s).

    The polite pool is gone: since February 2026 ``mailto`` raises no limits
    (https://help.openalex.org/api/deprecations/). Without a key, a request
    that names a real address in ``mailto`` counts against its network's
    keyless $0.10/day budget and a $1/day budget shared by every network
    that sends the same address, and answers ``429`` once either is spent;
    in this client ``mailto`` therefore only enriches the ``User-Agent``.
    A free API key (https://openalex.org/settings/api-key) carries its own
    $1/day budget and is required for cursor paging past the first page.
    """

    model_config = SettingsConfigDict(
        env_prefix="OPENALEX_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    uniform_pace_clears_rate_limits = True

    api_key: str | None = Field(
        default=None,
        repr=False,
        description="OpenAlex API key; loaded from the OPENALEX_API_KEY environment variable.",
    )
    auth_scheme: AuthScheme = Field(
        default="query",
        description="Send the key as the ``api_key`` query parameter or as an "
        "``Authorization: Bearer`` header.",
    )
    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)
    rate_limits: dict[str, float | None] = Field(default_factory=_default_rate_limits)
