"""Settings for the Thoth Open Metadata client.

Loaded from environment variables prefixed with ``THOTH_`` and a ``.env``
file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

DEFAULT_MAX_REQUESTS_PER_SECOND = 2.0
DEFAULT_MAX_CONCURRENCY = 2


class ThothSettings(BaseApiSettings):
    """Settings for :class:`bibliofabric.thoth.ThothClient`.

    Public GraphQL reads require no credentials.
    """

    model_config = SettingsConfigDict(
        env_prefix="THOTH_",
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
    "ThothSettings",
]
