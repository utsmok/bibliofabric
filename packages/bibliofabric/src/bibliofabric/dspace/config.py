"""Settings for the DSpace client.

Loaded from environment variables prefixed with ``DSPACE_`` and a ``.env``
file in the working directory. ``DSPACE_BASE_URL`` names the installation
and is required: the same REST API serves every DSpace 7 installation, so
there is no default.
"""

from pydantic import Field, field_validator
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: Path the REST API of a DSpace 7 installation serves under.
REST_API_PATH = "server/api"

#: DSpace publishes no rate limit. MIT and Harvard DASH sat behind AWS WAF
#: on 2026-12-29, which answered a CAPTCHA page to one request of a burst;
#: one request a second stayed below it.
DEFAULT_MAX_REQUESTS_PER_SECOND = 1.0
DEFAULT_MAX_CONCURRENCY = 5


class DspaceSettings(BaseApiSettings):
    """DSpace-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent``, and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings`. Public
    reads need no credential. The pace defaults to one request per second
    and five concurrent requests.
    """

    model_config = SettingsConfigDict(
        env_prefix="DSPACE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    base_url: str | None = None
    """Root URL of the DSpace 7 installation to talk to, for example
    ``https://dspace.mit.edu``. A trailing ``/server/api`` is removed. The
    settings build without it, so tools that list the clients can read them;
    the client raises :class:`ConfigurationError` until ``DSPACE_BASE_URL``
    names an installation, because the same REST API serves every
    installation and no default fits."""

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)

    @field_validator("base_url")
    @classmethod
    def _root_only(cls, value: str | None) -> str | None:
        """Keep the installation root, so one setting serves both spellings."""
        if value is None:
            return None
        root = value.strip().rstrip("/")
        return root.removesuffix(f"/{REST_API_PATH}")


def api_url(base_url: str) -> str:
    """Return the REST API URL of the installation at ``base_url``."""
    return f"{base_url.rstrip('/')}/{REST_API_PATH}"


__all__ = ["DspaceSettings", "api_url"]
