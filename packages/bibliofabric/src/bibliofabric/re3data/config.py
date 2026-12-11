"""Settings for the re3data API client.

Loaded from environment variables prefixed with ``RE3DATA_`` and a ``.env``
file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: re3data publishes no rate limit; the client paces requests at two per
#: second to keep the load on the shared registry light.
DEFAULT_MAX_REQUESTS_PER_SECOND = 2.0

#: re3data is a free community registry; the client uses one connection.
DEFAULT_MAX_CONCURRENCY = 1


class Re3dataSettings(BaseApiSettings):
    """re3data-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings`. Every
    route is public, so there are no credential fields. The defaults pace
    the client at two requests per second on one connection.
    """

    model_config = SettingsConfigDict(
        env_prefix="RE3DATA_",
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


__all__ = ["Re3dataSettings"]
