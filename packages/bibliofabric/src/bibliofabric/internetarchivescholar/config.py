"""Settings for the Internet Archive Scholar client.

Loaded from environment variables prefixed with ``INTERNETARCHIVESCHOLAR_``
and a ``.env`` file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: The source publishes no rate limit. The client keeps a polite pace of
#: one request per second.
DEFAULT_MAX_REQUESTS_PER_SECOND = 1.0
DEFAULT_MAX_CONCURRENCY = 2

#: Requests per second that the Wayback Machine tolerates. Measured by
#: fetchpdf on 2026-11-21 on 234 captures: at one request per second 125
#: downloads were refused, at one every 8 seconds 1 of 125. A refused
#: connection is how the Wayback Machine throttles; it sends no 429.
WAYBACK_REQUESTS_PER_SECOND = 0.125


def _default_rate_limits() -> dict[str, float | None]:
    """Return the per-class request limits: the ``wayback`` class of the download."""
    return {"wayback": WAYBACK_REQUESTS_PER_SECOND}


class InternetArchiveScholarSettings(BaseApiSettings):
    """Internet Archive Scholar client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings` and sets the
    defaults: one request per second, concurrency 2, and the ``wayback``
    rate class at one request every 8 seconds for capture downloads. The
    API needs no credentials; ``mailto`` lands in the ``User-Agent``.
    """

    model_config = SettingsConfigDict(
        env_prefix="INTERNETARCHIVESCHOLAR_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)
    rate_limits: dict[str, float | None] = Field(default_factory=_default_rate_limits)

    uniform_pace_clears_rate_limits = True


__all__ = [
    "DEFAULT_MAX_CONCURRENCY",
    "DEFAULT_MAX_REQUESTS_PER_SECOND",
    "WAYBACK_REQUESTS_PER_SECOND",
    "InternetArchiveScholarSettings",
]
