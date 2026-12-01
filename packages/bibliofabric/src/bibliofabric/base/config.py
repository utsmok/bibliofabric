"""Settings for the BASE client.

Loaded from environment variables prefixed with ``BASE_`` and a ``.env``
file in the working directory.
"""

from pydantic import Field, SecretStr
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: The BASE Interface Guide sets a limit of one request per second (1 QPS).
DEFAULT_MAX_REQUESTS_PER_SECOND = 1.0
DEFAULT_MAX_CONCURRENCY = 1


class BaseSettings(BaseApiSettings):
    """BASE-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings` and sets the
    documented pace (1 request per second, one request in flight). The API
    is credential-gated: access needs an IP whitelist entry or an ``apikey``
    parameter. ``api_key`` feeds that parameter; without it the client sends
    no ``apikey``.
    """

    model_config = SettingsConfigDict(
        env_prefix="BASE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)
    api_key: SecretStr | None = Field(default=None, repr=False)
