"""Settings for the OA Forward Registry client.

Loaded from environment variables prefixed with ``OAFORWARD_`` and a
``.env`` file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

DEFAULT_MAX_REQUESTS_PER_SECOND = 1.0
DEFAULT_MAX_CONCURRENCY = 2


class OaForwardSettings(BaseApiSettings):
    """Settings for :class:`bibliofabric.oaforward.OaForwardClient`.

    No credentials exist: the OA Forward Registry of Open Publishing
    Agreements is published as a public Google Sheets CSV export.
    ``follow_redirects`` defaults to ``True`` because Google redirects
    published CSV exports through ``googleusercontent.com``.
    """

    model_config = SettingsConfigDict(
        env_prefix="OAFORWARD_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    follow_redirects: bool = True
    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)


__all__ = [
    "DEFAULT_MAX_CONCURRENCY",
    "DEFAULT_MAX_REQUESTS_PER_SECOND",
    "OaForwardSettings",
]
