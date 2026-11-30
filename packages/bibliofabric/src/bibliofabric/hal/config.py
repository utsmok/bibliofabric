"""Settings for the HAL client.

Loaded from environment variables prefixed with ``HAL_`` and a ``.env`` file
in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: The HAL documentation asks clients to stay below 5 to 10 requests per
#: second. The default paces the client at a courtesy 3 requests per second.
DEFAULT_MAX_REQUESTS_PER_SECOND = 3.0
DEFAULT_MAX_CONCURRENCY = 2


class HalSettings(BaseApiSettings):
    """HAL-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings` and sets
    HAL defaults (3 req/s, concurrency 2). The API needs no credentials.
    """

    model_config = SettingsConfigDict(
        env_prefix="HAL_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)


__all__ = ["DEFAULT_MAX_CONCURRENCY", "DEFAULT_MAX_REQUESTS_PER_SECOND", "HalSettings"]
