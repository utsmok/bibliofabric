"""Settings for the DBLP client.

Loaded from environment variables prefixed with ``DBLP_`` and a ``.env``
file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric import __version__
from bibliofabric.config import BaseApiSettings

#: DBLP asks API consumers to keep at or below one request per second
#: (dblp FAQ, "How to use the dblp search API?"), and up to two requests
#: per second for identified applications on ``api.dblp.org/v1/``. The
#: default pace stays at one request per second.
DEFAULT_MAX_REQUESTS_PER_SECOND = 1.0

#: DBLP is a non-profit free service; the client uses one connection.
DEFAULT_MAX_CONCURRENCY = 1


def _default_app() -> str:
    """Default ``app=`` identifier sent to ``api.dblp.org/v1/``."""
    return f"bibliofabric_{__version__}"


class DblpSettings(BaseApiSettings):
    """DBLP-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings`. Every DBLP
    route is public, so there are no credential fields. ``app`` identifies
    the caller to ``https://api.dblp.org/v1/`` via the ``app=`` query
    parameter and defaults to ``bibliofabric_<version>``.
    """

    model_config = SettingsConfigDict(
        env_prefix="DBLP_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app: str | None = Field(default_factory=_default_app)
    """Application identifier sent as ``app=<name>_<version>`` (``DBLP_APP``)."""

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)


__all__ = [
    "DEFAULT_MAX_CONCURRENCY",
    "DEFAULT_MAX_REQUESTS_PER_SECOND",
    "DblpSettings",
]
