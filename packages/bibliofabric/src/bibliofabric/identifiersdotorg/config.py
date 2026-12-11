"""Settings for the Identifiers.org client.

Loaded from environment variables prefixed with ``IDENTIFIERSDOTORG_`` and a
``.env`` file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: Identifiers.org documents no numeric rate limit. The default keeps the
#: client at one request per second with two concurrent requests, the same
#: conservative pace the DOAJ client uses for an undocumented limit.
DEFAULT_MAX_REQUESTS_PER_SECOND = 1.0
DEFAULT_MAX_CONCURRENCY = 2


class IdentifiersDotOrgSettings(BaseApiSettings):
    """Identifiers.org client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings`. The
    resolution and registry routes need no credentials; prefix registration
    is a separate write workflow and out of scope.
    """

    model_config = SettingsConfigDict(
        env_prefix="IDENTIFIERSDOTORG_",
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
