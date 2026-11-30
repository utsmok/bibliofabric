"""Settings for the CORE API v3 client.

Loaded from environment variables prefixed with ``CORE_`` and a ``.env`` file
in the working directory.
"""

from pydantic import Field, SecretStr
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: Base URL of the CORE API v3.
CORE_API_BASE_URL = "https://api.core.ac.uk/v3"

#: CORE meters the API in daily tokens with a per-minute cap (10 requests per
#: minute unauthenticated and for academic plans, 25 for personal plans). One
#: request every 6.7 seconds stays inside the tightest documented cap.
DEFAULT_MAX_REQUESTS_PER_SECOND = 0.15

#: One connection at a time; the source documents no benefit from more.
DEFAULT_MAX_CONCURRENCY = 1


class CoreSettings(BaseApiSettings):
    """CORE-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings` and sets
    CORE defaults (0.15 requests per second, concurrency 1) for the
    token-based quota the CORE API documents. Requests work without a key at
    the small unauthenticated quota; a key raises it. Register at
    https://core.ac.uk/services/api.
    """

    model_config = SettingsConfigDict(
        env_prefix="CORE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    api_key: SecretStr | None = Field(
        default=None,
        repr=False,
        description="CORE API key; loaded from the CORE_API_KEY environment "
        "variable and sent as an ``Authorization: Bearer`` header.",
    )
    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)


__all__ = ["CORE_API_BASE_URL", "CoreSettings"]
