"""Settings for the Mendeley Data client.

Loaded from environment variables prefixed with ``MENDELEYDATA_`` and a
``.env`` file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: Mendeley Data publishes no rate limit for its public API. The client
#: keeps a polite pace of two requests per second.
DEFAULT_MAX_REQUESTS_PER_SECOND = 2.0
DEFAULT_MAX_CONCURRENCY = 5


class MendeleyDataSettings(BaseApiSettings):
    """Mendeley Data-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings` and sets
    Mendeley Data defaults: two requests per second and concurrency 5. The
    public API needs no credentials; ``mailto`` lands in the ``User-Agent``.
    """

    model_config = SettingsConfigDict(
        env_prefix="MENDELEYDATA_",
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
    "MendeleyDataSettings",
]
