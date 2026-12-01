"""Settings for the PubMed (NCBI E-utilities) client.

Loaded from environment variables prefixed with ``PUBMED_`` and a ``.env``
file in the working directory.
"""

from pydantic import Field, SecretStr
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings
from bibliofabric.exceptions import ConfigurationError

#: NCBI allows 3 requests per second without an API key (10 with one).
#: The default paces the client at the keyless limit.
DEFAULT_MAX_REQUESTS_PER_SECOND = 3.0
DEFAULT_MAX_CONCURRENCY = 2


class PubmedSettings(BaseApiSettings):
    """PubMed-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings` and sets the
    keyless defaults (3 req/s, concurrency 2). ``api_key`` raises the
    upstream ceiling to 10 req/s; pass
    ``PUBMED_MAX_REQUESTS_PER_SECOND=10`` to use it.
    """

    model_config = SettingsConfigDict(
        env_prefix="PUBMED_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)

    api_key: SecretStr | None = Field(default=None, repr=False)
    """NCBI API key, sent as the ``api_key`` query parameter and redacted
    from logs."""

    tool: str | None = "bibliofabric"
    """Value of the ``tool`` query parameter NCBI asks every caller to send."""

    email: str | None = None
    """Value of the ``email`` query parameter NCBI asks every caller to send."""


def common_params(settings: PubmedSettings) -> dict[str, str]:
    """Return the ``tool``/``email`` contact parameters of ``settings``."""
    return {
        key: value
        for key, value in (("tool", settings.tool), ("email", settings.email))
        if value
    }


def pubmed_settings_of(client: object) -> PubmedSettings:
    """Return the :class:`PubmedSettings` a client was built with.

    Raises :class:`bibliofabric.exceptions.ConfigurationError` when the
    client carries foreign settings; only ``PubmedClient`` builds resources,
    so that is a construction bug, not a data condition.
    """
    settings = getattr(client, "_settings", None)
    if not isinstance(settings, PubmedSettings):
        raise ConfigurationError(
            "PubMed resources need PubmedSettings; build the client "
            "through PubmedClient."
        )
    return settings


__all__ = ["PubmedSettings", "common_params", "pubmed_settings_of"]
