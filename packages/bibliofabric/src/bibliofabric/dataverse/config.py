"""Settings for the Dataverse client.

Loaded from environment variables prefixed with ``DATAVERSE_`` and a
``.env`` file in the working directory.
"""

from pydantic import Field, SecretStr
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: No published rate limit exists, so the default pace of one request per
#: second stays well under two requests per second.
DEFAULT_MAX_REQUESTS_PER_SECOND = 1.0
DEFAULT_MAX_CONCURRENCY = 5


class DataverseSettings(BaseApiSettings):
    """Dataverse-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``rate_limits``,
    ``user_agent``, and ``mailto`` from
    :class:`bibliofabric.config.BaseApiSettings`. Public reads need no
    credentials. The base URL is a setting because the same API serves
    every Dataverse installation; the default points at the Harvard
    installation.

    Note that Harvard Dataverse may throttle or block anonymous requests
    from cloud IP ranges with HTTP 429 or HTTP 403. When running from a
    cloud environment, pass ``base_url`` (or set ``DATAVERSE_BASE_URL``)
    to target another public Dataverse installation (for example
    ``https://dataverse.nl/api/v1/`` or ``https://borealisdata.ca/api/v1/``),
    or configure ``DATAVERSE_API_KEY`` to authenticate with
    ``X-Dataverse-key``.
    """

    model_config = SettingsConfigDict(
        env_prefix="DATAVERSE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    base_url: str = Field(default="https://dataverse.harvard.edu/api/v1/")
    """API base URL of the Dataverse installation to talk to.

    Defaults to Harvard Dataverse; override via ``base_url`` or
    ``DATAVERSE_BASE_URL`` when querying another installation or avoiding
    Harvard cloud-IP throttling.
    """

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)
    api_key: SecretStr | None = Field(default=None, repr=False)
    """Optional Dataverse API token (``DATAVERSE_API_KEY``).

    Sent as the ``X-Dataverse-key`` header. Private data and the write
    routes need it; public reads work without it, though authenticating
    can also help when an installation throttles anonymous callers.
    """
