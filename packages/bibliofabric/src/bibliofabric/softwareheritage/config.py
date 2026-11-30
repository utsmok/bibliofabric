"""Settings for the Software Heritage archive client.

Loaded from environment variables prefixed with ``SOFTWAREHERITAGE_`` and a
``.env`` file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: Anonymous callers may spend 120 requests per hour on the archive API. The
#: default pace of one request every 30 seconds spends that budget evenly, so
#: a caller never trips the limit.
DEFAULT_REQUESTS_PER_SECOND = 1 / 30

DEFAULT_MAX_CONCURRENCY = 1


class SoftwareHeritageSettings(BaseApiSettings):
    """Software Heritage-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_concurrency``, ``max_requests_per_second``, ``rate_limits``,
    ``user_agent``, and ``mailto`` from
    :class:`bibliofabric.config.BaseApiSettings`. The defaults pace the client
    to one request every 30 seconds, one request in flight, because the
    archive API admits 120 anonymous requests per hour. The API needs no
    credentials; authenticated access (for example the graph API on
    ``graph.softwareheritage.org``) is not part of this client.
    """

    model_config = SettingsConfigDict(
        env_prefix="SOFTWAREHERITAGE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    max_requests_per_second: float | None = Field(
        default=DEFAULT_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)


__all__ = ["SoftwareHeritageSettings"]
