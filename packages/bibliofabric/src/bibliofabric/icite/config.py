"""Settings for the NIH iCite API client.

Loaded from environment variables prefixed with ``ICITE_`` and a ``.env``
file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: iCite publishes no rate limit and sends no rate-limit headers; the
#: default stays at two requests per second to be a polite keyless caller.
DEFAULT_MAX_REQUESTS_PER_SECOND = 2.0
DEFAULT_MAX_CONCURRENCY = 3


class ICiteSettings(BaseApiSettings):
    """iCite-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``rate_limits``,
    ``user_agent`` and ``mailto`` from
    :class:`bibliofabric.config.BaseApiSettings`. The API needs no
    credentials.
    """

    model_config = SettingsConfigDict(
        env_prefix="ICITE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    cache_ttl: int = Field(default=2592000, gt=0)
    """Cached GET responses stay fresh for 30 days; citation metrics move slowly."""

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)
