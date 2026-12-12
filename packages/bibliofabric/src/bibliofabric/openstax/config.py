"""Settings for the OpenStax client.

Loaded from environment variables prefixed with ``OPENSTAX_`` and a
``.env`` file in the working directory. The CMS API needs no credentials.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: OpenStax publishes no documented rate limit for the CMS API. The client
#: stays at two requests per second by default.
DEFAULT_MAX_REQUESTS_PER_SECOND = 2.0

#: Two concurrent requests; the catalog is small and static.
DEFAULT_MAX_CONCURRENCY = 2


class OpenStaxSettings(BaseApiSettings):
    """OpenStax client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent``, and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings`. Defaults:
    2 requests per second and 2 concurrent requests. No credentials exist.
    """

    model_config = SettingsConfigDict(
        env_prefix="OPENSTAX_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)


__all__ = [
    "DEFAULT_MAX_CONCURRENCY",
    "DEFAULT_MAX_REQUESTS_PER_SECOND",
    "OpenStaxSettings",
]
