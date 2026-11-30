"""Settings for the NIH RePORTER API v2 client.

Loaded from environment variables prefixed with ``NIHREPORTER_`` and a
``.env`` file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: NIH asks API users to send no more than one request per second. The
#: default paces the client at exactly that rate.
DEFAULT_MAX_REQUESTS_PER_SECOND = 1.0

#: One connection at a time; the source documents no benefit from more.
DEFAULT_MAX_CONCURRENCY = 1


class NihReporterSettings(BaseApiSettings):
    """NIH RePORTER specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings` and sets NIH
    defaults (1 request per second, concurrency 1) for the one-request-per-
    second policy the NIH RePORTER API site documents. The API is public
    domain data of the United States government; the client sends no
    credentials.
    """

    model_config = SettingsConfigDict(
        env_prefix="NIHREPORTER_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)
