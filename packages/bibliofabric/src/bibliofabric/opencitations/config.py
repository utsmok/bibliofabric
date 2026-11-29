"""Settings for the OpenCitations client.

Loaded from environment variables prefixed with ``OPENCITATIONS_`` and a
``.env`` file in the working directory.
"""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: Both APIs document a limit of 180 requests per minute per IP address
#: (3 requests per second). The optional OpenCitations Access Token, which
#: is free and counts unique users, does not change this limit; the client
#: sends no token (see ``OpenCitationsClient`` for how a caller can send one).
DEFAULT_MAX_REQUESTS_PER_SECOND = 3.0
DEFAULT_MAX_CONCURRENCY = 3


class OpenCitationsSettings(BaseApiSettings):
    """OpenCitations client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings` and sets the
    documented pace (3 req/s, concurrency 3). The APIs need no credentials.
    """

    model_config = SettingsConfigDict(
        env_prefix="OPENCITATIONS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)


@lru_cache
def get_settings() -> OpenCitationsSettings:
    """Return the process-wide settings, loaded once from the environment."""
    return OpenCitationsSettings()
