"""Settings for the National Social Sciences Database client.

Loaded from environment variables prefixed with ``NSSD_`` and a ``.env``
file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: NSSD is a publicly funded service and publishes no rate limit. The
#: defaults pace the client to one request per second with two concurrent
#: requests, which matches per-query research use and stays well below the
#: bulk downloading that the copyright statement forbids.
DEFAULT_MAX_REQUESTS_PER_SECOND = 1.0
DEFAULT_MAX_CONCURRENCY = 2


class NssdSettings(BaseApiSettings):
    """NSSD-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``rate_limits``,
    ``user_agent`` and ``mailto`` from
    :class:`bibliofabric.config.BaseApiSettings`. The database needs no
    credentials.
    """

    model_config = SettingsConfigDict(
        env_prefix="NSSD_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)


__all__ = ["NssdSettings"]
