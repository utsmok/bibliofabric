"""Settings for the ChemRxiv API client.

Loaded from environment variables prefixed with ``CHEMRXIV_`` and a ``.env``
file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings, resolve_settings

#: The ChemRxiv API publishes no rate limit. One request per second over one
#: connection keeps a long harvest polite; the retired engage instance never
#: answered faster anyway.
DEFAULT_MAX_REQUESTS_PER_SECOND = 1.0
DEFAULT_MAX_CONCURRENCY = 1


#: One request per second over one connection, mirrored in the settings
#: defaults and exported under the client's constant spelling.
CHEMRXIV_DEFAULT_REQUESTS_PER_SECOND = DEFAULT_MAX_REQUESTS_PER_SECOND
CHEMRXIV_DEFAULT_CONCURRENCY = DEFAULT_MAX_CONCURRENCY


class ChemRxivSettings(BaseApiSettings):
    """ChemRxiv-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings`. The API
    needs no credentials; write routes do not exist on the public surface.
    """

    model_config = SettingsConfigDict(
        env_prefix="CHEMRXIV_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    base_url: str | None = None
    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)


__all__ = [
    "ChemRxivSettings",
    "DEFAULT_MAX_CONCURRENCY",
    "DEFAULT_MAX_REQUESTS_PER_SECOND",
    "resolve_settings",
]
