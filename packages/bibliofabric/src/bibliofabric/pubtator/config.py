"""Settings for the PubTator 3 client.

Loaded from environment variables prefixed with ``PUBTATOR_`` and a ``.env``
file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: PubTator 3 asks callers to stay at or below 3 requests per second and to
#: serialize their calls; the default settings pace the client at that limit.
#: The API needs no key. Bulk annotation dumps go through the NCBI FTP site
#: (``ftp.ncbi.nlm.nih.gov/pub/lu/PubTator3/``) instead of the API.
DEFAULT_MAX_REQUESTS_PER_SECOND = 3.0
DEFAULT_MAX_CONCURRENCY = 2


class PubtatorSettings(BaseApiSettings):
    """PubTator 3 client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings` and sets the
    upstream default pace (3 req/s, concurrency 2). The API takes no key, so
    there is nothing to configure beyond the base fields.
    """

    model_config = SettingsConfigDict(
        env_prefix="PUBTATOR_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)


__all__ = [
    "DEFAULT_MAX_CONCURRENCY",
    "DEFAULT_MAX_REQUESTS_PER_SECOND",
    "PubtatorSettings",
]
