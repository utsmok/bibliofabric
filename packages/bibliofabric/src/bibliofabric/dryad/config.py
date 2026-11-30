"""Settings for the Dryad client.

Loaded from environment variables prefixed with ``DRYAD_`` and a ``.env``
file in the working directory.
"""

from pydantic import Field, SecretStr
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: Callers without credentials may send 30 requests per minute. The default
#: pace of one request every 2 seconds stays inside that limit.
DEFAULT_MAX_REQUESTS_PER_SECOND = 0.5
DEFAULT_MAX_CONCURRENCY = 2


class DryadSettings(BaseApiSettings):
    """Dryad-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings` and sets
    Dryad defaults: one request every 2 seconds, which is the pace of the
    documented 30 requests per minute for callers without credentials, and
    concurrency 2. Public metadata reads need no credentials.

    ``client_id`` and ``client_secret`` come from a Dryad user account
    (Applications page). When both are set, the client fetches a bearer
    token through the OAuth2 client-credentials flow; the token lifts the
    rate limit and is required for the file download routes.
    """

    model_config = SettingsConfigDict(
        env_prefix="DRYAD_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)

    client_id: str | None = Field(default=None, repr=False)
    """OAuth2 client id of a Dryad application; ``None`` reads anonymously."""

    client_secret: SecretStr | None = Field(default=None, repr=False)
    """OAuth2 client secret of a Dryad application; ``None`` reads
    anonymously. Read it with ``get_secret_value()``."""


__all__ = [
    "DEFAULT_MAX_CONCURRENCY",
    "DEFAULT_MAX_REQUESTS_PER_SECOND",
    "DryadSettings",
]
