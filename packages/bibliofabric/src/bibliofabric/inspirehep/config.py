"""Settings for the INSPIRE-HEP API client.

Loaded from environment variables prefixed with ``INSPIREHEP_`` and a
``.env`` file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: INSPIRE allows every IP 15 requests in a 5 second window, and a blocked
#: request counts against the window. The default pace of 2 requests per
#: second stays well inside that limit.
DEFAULT_MAX_REQUESTS_PER_SECOND = 2.0
DEFAULT_MAX_CONCURRENCY = 2


class InspireHepSettings(BaseApiSettings):
    """INSPIRE-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``rate_limits``,
    ``user_agent`` and ``mailto`` from
    :class:`bibliofabric.config.BaseApiSettings` and sets INSPIRE defaults:
    2 requests per second and concurrency 2, inside the documented limit of
    15 requests per 5 seconds per IP. The API needs no credentials, and
    ``mailto`` only sets the contact address in the ``User-Agent``.
    """

    model_config = SettingsConfigDict(
        env_prefix="INSPIREHEP_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)

    uniform_pace_clears_rate_limits = True


__all__ = ["InspireHepSettings"]
