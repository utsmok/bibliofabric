"""Settings for the NASA ADS API client.

Loaded from environment variables prefixed with ``NASADS_`` and a ``.env``
file in the working directory.
"""

from pydantic import Field, SecretStr
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: ADS meters its API with per-endpoint daily quotas (5,000 searches/day in
#: the documented example; 100 bigquery requests/day) rather than a
#: requests-per-second figure. One request per second at one connection
#: spends a daily quota no faster than the day and is a courteous default.
DEFAULT_MAX_REQUESTS_PER_SECOND = 1.0
DEFAULT_MAX_CONCURRENCY = 1


class NasAdsSettings(BaseApiSettings):
    """NASA ADS specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``rate_limits``,
    ``user_agent`` and ``mailto`` from
    :class:`bibliofabric.config.BaseApiSettings` and sets NASA ADS defaults
    (1 request per second, concurrency 1). Every route needs a token; get
    one at https://ui.adsabs.harvard.edu/user/settings/token and set it as
    ``api_token`` or through the ``NASADS_API_TOKEN`` environment variable.
    ``api_token`` is a ``SecretStr``; read it with ``get_secret_value()``.
    ADS reports daily quotas per endpoint in the ``X-RateLimit-*`` response
    headers, reset at midnight UTC; the bigquery route allows about 100
    requests per day.
    """

    model_config = SettingsConfigDict(
        env_prefix="NASADS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)
    api_token: SecretStr | None = Field(default=None, repr=False)
