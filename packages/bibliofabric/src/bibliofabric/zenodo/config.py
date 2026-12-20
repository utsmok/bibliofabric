"""Settings for the Zenodo client.

Loaded from environment variables prefixed with ``ZENODO_`` and a
``.env`` file in the working directory.
"""

from pydantic import Field, SecretStr
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

from .dialect import ZENODO_SEARCH_RATE_CLASS, ZENODO_SEARCH_REQUESTS_PER_SECOND

#: Every route except the two search routes allows 133 requests per minute
#: without a token (about 2.2 per second). The default stays below it.
DEFAULT_MAX_REQUESTS_PER_SECOND = 2.0
DEFAULT_MAX_CONCURRENCY = 5

#: Default OAuth2 scope for unattended ``client_credentials`` depositions.
DEFAULT_OAUTH_SCOPE = "deposit:write deposit:actions"


def _default_rate_limits() -> dict[str, float | None]:
    """Return the per-class request limits: the ``search`` class of the search routes."""
    return {ZENODO_SEARCH_RATE_CLASS: ZENODO_SEARCH_REQUESTS_PER_SECOND}


class ZenodoSettings(BaseApiSettings):
    """Zenodo-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``rate_limits``,
    ``user_agent`` and ``mailto`` from :class:`bibliofabric.config.BaseApiSettings`
    and sets Zenodo defaults: 2 requests per second, concurrency 5, and a
    ``search`` class at one request every 2 seconds for the two search
    routes, which allow 30 requests per minute without a token. Public
    reads need no credentials. Zenodo rejects requests without a
    ``User-Agent`` header; the client always sends one.

    Authentication supports either a personal ``api_token``
    (``ZENODO_API_TOKEN``) or confidential OAuth2 ``client_credentials``
    (``ZENODO_OAUTH_CLIENT_ID`` + ``ZENODO_OAUTH_CLIENT_SECRET`` + optional
    ``ZENODO_OAUTH_SCOPE``).
    """

    model_config = SettingsConfigDict(
        env_prefix="ZENODO_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)
    rate_limits: dict[str, float | None] = Field(default_factory=_default_rate_limits)
    api_token: str | None = Field(default=None, repr=False)
    """Optional Zenodo personal access token (``ZENODO_API_TOKEN``)."""

    oauth_client_id: str | None = Field(default=None, repr=False)
    """Optional Zenodo OAuth2 client id (``ZENODO_OAUTH_CLIENT_ID``)."""

    oauth_client_secret: SecretStr | None = Field(default=None, repr=False)
    """Optional Zenodo OAuth2 client secret (``ZENODO_OAUTH_CLIENT_SECRET``)."""

    oauth_scope: str | None = Field(default=DEFAULT_OAUTH_SCOPE)
    """OAuth2 scope requested for ``client_credentials`` (``ZENODO_OAUTH_SCOPE``)."""

    uniform_pace_clears_rate_limits = True


__all__ = [
    "DEFAULT_MAX_CONCURRENCY",
    "DEFAULT_MAX_REQUESTS_PER_SECOND",
    "DEFAULT_OAUTH_SCOPE",
    "ZenodoSettings",
]
