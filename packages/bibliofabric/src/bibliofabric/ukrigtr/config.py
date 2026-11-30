"""Settings for the UKRI Gateway to Research client.

Loaded from environment variables prefixed with ``UKRIGTR_`` and a ``.env``
file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: The Gateway to Research API publishes no numeric rate limit; upstream asks
#: clients to "moderate the requests they make in any particular time window".
#: The default paces the client at 2 requests per second.
DEFAULT_MAX_REQUESTS_PER_SECOND = 2.0
DEFAULT_MAX_CONCURRENCY = 2


class UkriGtrSettings(BaseApiSettings):
    """Gateway to Research client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings` and sets
    Gateway to Research defaults (2 requests per second, concurrency 2).
    The API needs no credentials.
    """

    model_config = SettingsConfigDict(
        env_prefix="UKRIGTR_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)
