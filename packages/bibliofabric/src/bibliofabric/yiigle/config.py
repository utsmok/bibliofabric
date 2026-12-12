"""Settings for the Yiigle client.

Loaded from environment variables prefixed with ``YIIGLE_`` and a ``.env``
file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: Yiigle publishes no rate limit and sends no rate-limit headers; the
#: default stays at one request per second to be a polite keyless caller
#: of the Chinese Medical Association's platform.
DEFAULT_MAX_REQUESTS_PER_SECOND = 1.0
DEFAULT_MAX_CONCURRENCY = 2


class YiigleSettings(BaseApiSettings):
    """Yiigle-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``rate_limits``,
    ``user_agent`` and ``mailto`` from
    :class:`bibliofabric.config.BaseApiSettings`. The database needs no
    credentials.
    """

    model_config = SettingsConfigDict(
        env_prefix="YIIGLE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)


__all__ = ["YiigleSettings"]
