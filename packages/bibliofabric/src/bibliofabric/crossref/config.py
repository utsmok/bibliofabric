"""Crossref settings for the Crossref API client."""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings


def _default_rate_limits() -> dict[str, float | None]:
    return {"single": 10.0, "list": 3.0, "datacitations": 3.0}


class CrossrefSettings(BaseApiSettings):
    """Crossref-specific tunables.

    Loaded from environment variables prefixed with ``CROSSREF_`` (or a
    ``.env`` file): ``CROSSREF_MAILTO`` for the polite pool, and
    ``CROSSREF_PLUS_TOKEN`` for a Metadata Plus key. Generic behavior
    (timeout, retries, pacing) is inherited from
    :class:`bibliofabric.config.BaseApiSettings`.
    """

    model_config = SettingsConfigDict(
        env_prefix="CROSSREF_", env_file=".env", extra="ignore"
    )

    #: Defaults for the Crossref polite pool: top-level ``/works`` searches
    #: are the ``list`` class at 3 requests/s, the beta data citations route
    #: the ``datacitations`` class at 3 requests/s, everything else (single
    #: records, scoped ``/.../works`` routes, other routes) the ``single``
    #: class at 10 requests/s; ``max_concurrency`` is shared. When left unset,
    #: :class:`CrossrefClient` selects pool-aware defaults for Public,
    #: Polite, or Metadata Plus credentials.
    rate_limits: dict[str, float | None] = Field(default_factory=_default_rate_limits)
    max_requests_per_second: float | None = Field(default=3.0, gt=0)
    max_concurrency: int = Field(default=3, gt=0)

    uniform_pace_clears_rate_limits = True

    #: Contact email; sent as the ``mailto`` query parameter so requests land
    #: in the Crossref polite pool.
    mailto: str | None = None

    #: Metadata Plus key, sent as ``crossref-api-key: Bearer <token>``;
    #: hidden from ``repr()`` so logs and tracebacks do not carry the key.
    plus_token: str | None = Field(default=None, repr=False)


def get_settings() -> CrossrefSettings:
    """Provide cached access to application settings."""
    return CrossrefSettings()
