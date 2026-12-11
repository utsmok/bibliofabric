"""Settings for the Jisc Open Policy Finder client.

Loaded from environment variables prefixed with ``OPENPOLICYFINDER_`` and a
``.env`` file in the working directory.
"""

from pydantic import Field, SecretStr
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings


class OpenPolicyFinderSettings(BaseApiSettings):
    """Open Policy Finder client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings`. Jisc
    publishes no request-rate budget for the API, so the client keeps the
    core defaults and lets callers pace themselves.

    Every API route needs an API key. Request one from Jisc and set
    ``OPENPOLICYFINDER_API_KEY`` (or pass ``api_key=`` to the client); the
    key travels in the ``x-api-key`` header.
    """

    model_config = SettingsConfigDict(
        env_prefix="OPENPOLICYFINDER_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    cache_ttl: int = Field(default=2592000, gt=0)
    """Cached GET responses stay fresh for 30 days; registry records change slowly."""

    api_key: SecretStr | None = Field(default=None, repr=False)
    """The API key every Open Policy Finder route requires.

    Sent as the ``x-api-key`` request header. Without it the API rejects
    every request, so the client raises :class:`bibliofabric.AuthError` on
    the first call. Read the value with ``get_secret_value()``.
    """
