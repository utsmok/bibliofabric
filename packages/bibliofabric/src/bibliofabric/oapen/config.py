"""Settings for the OAPEN client.

Loaded from environment variables prefixed with ``OAPEN_`` and a ``.env``
file in the working directory.
"""

from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings


class OapenSettings(BaseApiSettings):
    """OAPEN-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``rate_limits``,
    ``user_agent`` and ``mailto`` from
    :class:`bibliofabric.config.BaseApiSettings`. Public reads need no
    credentials, and the OAPEN documentation mentions no API key.
    """

    model_config = SettingsConfigDict(
        env_prefix="OAPEN_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


__all__ = ["OapenSettings"]
