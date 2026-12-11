"""Settings for the lobid-gnd client.

Loaded from environment variables prefixed with ``LOBIDGND_`` and a
``.env`` file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: The lobid usage policy asks for at most 6000 simple lookups per minute
#: and 30 complex searches per minute, with no published hard limit. The
#: default paces the client at 2 requests per second, which stays inside
#: both figures.
DEFAULT_MAX_REQUESTS_PER_SECOND = 2.0
DEFAULT_MAX_CONCURRENCY = 2


class LobidGndSettings(BaseApiSettings):
    """lobid-gnd client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings` and sets
    lobid-gnd defaults (2 req/s, concurrency 2). The API needs no
    credentials; lobid asks for a descriptive ``User-Agent``, which the
    ``mailto`` keyword of the client feeds.
    """

    model_config = SettingsConfigDict(
        env_prefix="LOBIDGND_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    cache_ttl: int = Field(default=2592000, gt=0)
    """Cached GET responses stay fresh for 30 days; registry records change slowly."""

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)
