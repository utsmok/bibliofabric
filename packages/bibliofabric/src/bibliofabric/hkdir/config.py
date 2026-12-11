"""Settings for the HK-dir kanalregister client.

Loaded from environment variables prefixed with ``HKDIR_`` and a ``.env``
file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: HK-dir names no rate limit for the kanalregister API; the roadmap
#: catalog caps it at two requests per second. The default keeps the
#: client at half of that cap.
DEFAULT_MAX_REQUESTS_PER_SECOND = 1.0
DEFAULT_MAX_CONCURRENCY = 2


class HkdirSettings(BaseApiSettings):
    """HK-dir kanalregister client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings` and sets
    defaults of 1 request per second and concurrency 2. The API needs no
    credentials; the GDPR-shielded DBH tables behind Feide tokens are out
    of scope.
    """

    model_config = SettingsConfigDict(
        env_prefix="HKDIR_",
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
