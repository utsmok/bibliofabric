"""Settings for the RAiD Federation API client.

Loaded from environment variables prefixed with ``RAID_`` and a ``.env``
file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: The API enforces no rate limit and asks for fair use: page through
#: results sequentially rather than in parallel. The default keeps the
#: client at a courtesy pace of 2 requests per second.
DEFAULT_MAX_REQUESTS_PER_SECOND = 2.0
DEFAULT_MAX_CONCURRENCY = 2


class RaidSettings(BaseApiSettings):
    """RAiD Federation API client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``rate_limits``,
    ``user_agent`` and ``mailto`` from
    :class:`bibliofabric.config.BaseApiSettings` and sets RAiD defaults
    (2 req/s, concurrency 2). The API is public and read-only; it needs no
    credentials.
    """

    model_config = SettingsConfigDict(
        env_prefix="RAID_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)
