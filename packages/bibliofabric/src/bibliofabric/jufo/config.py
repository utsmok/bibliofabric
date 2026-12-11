"""Settings for the JUFO publication channel API client.

Loaded from environment variables prefixed with ``JUFO_`` and a ``.env``
file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: The JUFO REST API documents no rate limit; the client paces itself to
#: two requests per second to stay light on the shared service.
DEFAULT_MAX_REQUESTS_PER_SECOND = 2.0
DEFAULT_MAX_CONCURRENCY = 2


class JufoSettings(BaseApiSettings):
    """JUFO-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent``, and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings` and sets
    JUFO defaults: 2 requests per second and concurrency 2. The API needs
    no credentials.
    """

    model_config = SettingsConfigDict(
        env_prefix="JUFO_",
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
