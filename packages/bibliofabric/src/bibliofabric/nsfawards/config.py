"""Settings for the NSF Award Search client.

Loaded from environment variables prefixed with ``NSFAWARDS_`` and a ``.env``
file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: The NSF publishes no rate limit for the award APIs. The default paces
#: the client at a courtesy 2 requests per second.
DEFAULT_MAX_REQUESTS_PER_SECOND = 2.0
DEFAULT_MAX_CONCURRENCY = 2


class NsfAwardsSettings(BaseApiSettings):
    """NSF Award Search client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings`. The API
    needs no credentials: every award, lookup, and export route answers
    without a key.
    """

    model_config = SettingsConfigDict(
        env_prefix="NSFAWARDS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)


__all__ = ["NsfAwardsSettings"]
