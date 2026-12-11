"""Settings for the Mir@bel API client.

Loaded from environment variables prefixed with ``MIRABEL_`` and a ``.env``
file in the working directory.
"""

from pydantic import Field, SecretStr
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: Mir@bel asks API consumers to stay at two requests per second. The default
#: keeps the client at half of that to share the quota with other tooling.
DEFAULT_MAX_REQUESTS_PER_SECOND = 1.0
DEFAULT_MAX_CONCURRENCY = 2


class MirabelSettings(BaseApiSettings):
    """Mir@bel-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings` and sets
    Mir@bel defaults (1 request per second, concurrency 2).

    ``partner_key`` is the private partner key (``partenaire`` query
    parameter) that a Mir@bel partner activates on their administration
    page. It unlocks the ``/mes/`` routes and the partner-scoped fields
    (``url_proxy``, ``identifiantpartenaire``) of the public access routes.
    """

    model_config = SettingsConfigDict(
        env_prefix="MIRABEL_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    cache_ttl: int = Field(default=2592000, gt=0)
    """Cached GET responses stay fresh for 30 days; registry records change slowly."""

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)

    partner_key: SecretStr | None = Field(default=None, repr=False)


__all__ = [
    "DEFAULT_MAX_CONCURRENCY",
    "DEFAULT_MAX_REQUESTS_PER_SECOND",
    "MirabelSettings",
]
