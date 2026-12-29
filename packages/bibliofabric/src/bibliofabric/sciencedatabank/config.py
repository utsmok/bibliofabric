"""Settings for the Science Data Bank client, loaded from the environment."""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

from .dialect import DEFAULT_BASE_URL, DEFAULT_DOWNLOAD_BASE_URL

#: The listing answered with ``x-ratelimit-replenish-rate: 50`` and
#: ``x-ratelimit-burst-capacity: 100`` on 2026-12-29. The default stays well
#: under that: one tree walk lists one folder at a time and needs no burst.
DEFAULT_MAX_REQUESTS_PER_SECOND = 5.0
DEFAULT_MAX_CONCURRENCY = 4


class ScienceDataBankSettings(BaseApiSettings):
    """Science Data Bank client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings` and sets the
    repository defaults (5 req/s, concurrency 4). Neither the listing nor the
    download host needs a credential.
    """

    model_config = SettingsConfigDict(
        env_prefix="SCIENCEDATABANK_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    base_url: str = DEFAULT_BASE_URL
    """Base URL of the file tree listing."""

    download_base_url: str = DEFAULT_DOWNLOAD_BASE_URL
    """Base URL of single-file downloads (the ``fileId`` query parameter is
    appended)."""

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)


__all__ = ["ScienceDataBankSettings"]
