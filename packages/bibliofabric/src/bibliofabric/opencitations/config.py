"""Settings for the OpenCitations client.

Loaded from environment variables prefixed with ``OPENCITATIONS_`` and a
``.env`` file in the working directory.
"""

from pydantic import Field, SecretStr
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: Both APIs document a limit of 180 requests per minute per IP address
#: (3 requests per second). The optional OpenCitations Access Token
#: (``OPENCITATIONS_ACCESS_TOKEN``) is free and counts unique users; when
#: configured it is sent in the ``authorization`` header (redacted from logs
#: and errors).
DEFAULT_MAX_REQUESTS_PER_SECOND = 3.0
DEFAULT_MAX_CONCURRENCY = 3


class OpenCitationsSettings(BaseApiSettings):
    """OpenCitations client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings` and sets the
    documented pace (3 req/s, concurrency 3). The APIs need no credentials;
    ``access_token`` is optional.
    """

    model_config = SettingsConfigDict(
        env_prefix="OPENCITATIONS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    access_token: SecretStr | None = Field(default=None, repr=False)
    """Optional OpenCitations Access Token (``OPENCITATIONS_ACCESS_TOKEN``)."""

    cache_ttl: int = Field(default=86400, gt=0)
    """Cached GET responses stay fresh for one day; citation counts change daily."""

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)
