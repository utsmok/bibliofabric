"""Settings for the Open Textbook Library API client.

Loaded from environment variables prefixed with ``OPENTEXTBOOKLIBRARY_`` and
a ``.env`` file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: The API publishes no rate limit. The client stays polite to the shared
#: Rails application with two requests per second and four concurrent
#: requests.
DEFAULT_MAX_REQUESTS_PER_SECOND = 2.0
DEFAULT_MAX_CONCURRENCY = 4


class OpenTextbookLibrarySettings(BaseApiSettings):
    """Open Textbook Library client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``rate_limits``,
    ``user_agent`` and ``mailto`` from
    :class:`bibliofabric.config.BaseApiSettings`. The API needs no
    credentials.
    """

    model_config = SettingsConfigDict(
        env_prefix="OPENTEXTBOOKLIBRARY_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)


__all__ = ["OpenTextbookLibrarySettings"]
