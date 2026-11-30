"""Settings for the OSF Preprints client.

Loaded from environment variables prefixed with ``OSFPREPRINTS_`` and a
``.env`` file in the working directory.
"""

from pydantic import Field, SecretStr
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: The OSF API publishes no request-rate contract. The default paces the
#: client at one request per second.
DEFAULT_MAX_REQUESTS_PER_SECOND = 1.0
DEFAULT_MAX_CONCURRENCY = 2


class OsfPreprintsSettings(BaseApiSettings):
    """OSF Preprints-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings` and sets
    OSF defaults (1 request per second, concurrency 2). Public reads need
    no credentials; the client never sends them without an ``api_key``.
    """

    model_config = SettingsConfigDict(
        env_prefix="OSFPREPRINTS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)

    api_key: SecretStr | None = Field(default=None, repr=False)
    """Optional OSF personal token.

    Sent as ``Authorization: Bearer``; grants reads of private preprints and
    provider moderation data (moderators, subscriptions, withdraw requests,
    review actions). Public reads work without it. Token-backed behavior is
    unverified: no token was available when this client was written.
    """
