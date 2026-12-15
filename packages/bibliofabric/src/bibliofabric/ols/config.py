"""Settings for the EBI Ontology Lookup Service 4 client.

Loaded from environment variables prefixed with ``OLS_`` and a ``.env``
file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: EBI publishes no per-client rate limit for OLS4 and asks callers to be
#: reasonable; the default paces the client at 5 requests per second.
DEFAULT_MAX_REQUESTS_PER_SECOND = 5.0
DEFAULT_MAX_CONCURRENCY = 5


class OlsSettings(BaseApiSettings):
    """OLS4-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``rate_limits``,
    ``user_agent`` and ``mailto`` from
    :class:`bibliofabric.config.BaseApiSettings`. The API needs no
    credentials.
    """

    model_config = SettingsConfigDict(
        env_prefix="OLS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    cache_ttl: int = Field(default=2592000, gt=0)
    """Cached GET responses stay fresh for 30 days; ontology terms change slowly."""

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)


__all__ = [
    "DEFAULT_MAX_CONCURRENCY",
    "DEFAULT_MAX_REQUESTS_PER_SECOND",
    "OlsSettings",
]
