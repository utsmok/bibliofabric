"""Settings for the DBLP client.

Loaded from environment variables prefixed with ``DBLP_`` and a ``.env``
file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: DBLP asks API consumers to keep at or below one request per second
#: (dblp FAQ, "How to use the dblp search API?"). The default pace follows
#: that limit.
DEFAULT_MAX_REQUESTS_PER_SECOND = 1.0

#: DBLP is a non-profit free service; the client uses one connection.
DEFAULT_MAX_CONCURRENCY = 1


class DblpSettings(BaseApiSettings):
    """DBLP-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings`. Every DBLP
    route is public, so there are no credential fields. The defaults pace
    the client at the one request per second that DBLP requests, on one
    connection.
    """

    model_config = SettingsConfigDict(
        env_prefix="DBLP_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)


__all__ = ["DEFAULT_MAX_CONCURRENCY", "DEFAULT_MAX_REQUESTS_PER_SECOND", "DblpSettings"]
