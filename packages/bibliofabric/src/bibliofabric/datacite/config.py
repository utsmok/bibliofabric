"""Settings for the DataCite REST API client.

Loaded from environment variables prefixed with ``DATACITE_`` and a
``.env`` file in the working directory.
"""

from typing import Any

from pydantic import Field, model_validator
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: DataCite documents 500 anonymous requests per 5 minutes (~1.67 req/s) and
#: 1,000 requests per 5 minutes (~3.33 req/s) when identified via ``mailto``
#: in the ``User-Agent``, and sends no rate-limit headers. Defaults stay just
#: under each tier's budget.
ANONYMOUS_MAX_REQUESTS_PER_SECOND = 1.5
ANONYMOUS_MAX_CONCURRENCY = 3
IDENTIFIED_MAX_REQUESTS_PER_SECOND = 3.0
IDENTIFIED_MAX_CONCURRENCY = 5
DEFAULT_MAX_REQUESTS_PER_SECOND = ANONYMOUS_MAX_REQUESTS_PER_SECOND
DEFAULT_MAX_CONCURRENCY = ANONYMOUS_MAX_CONCURRENCY


class DataCiteSettings(BaseApiSettings):
    """DataCite-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings` and derives
    DataCite pacing defaults from whether ``mailto`` is set: 1.5 req/s
    (concurrency 3) for unidentified callers, or 3.0 req/s (concurrency 5)
    when ``mailto`` is present. Public reads need no credentials; the client
    never sends them.
    """

    model_config = SettingsConfigDict(
        env_prefix="DATACITE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)

    @classmethod
    def _tier_defaults(cls, mailto: str | None) -> tuple[float, int]:
        """Return ``(max_requests_per_second, max_concurrency)`` for ``mailto``."""
        if (mailto or "").strip():
            return IDENTIFIED_MAX_REQUESTS_PER_SECOND, IDENTIFIED_MAX_CONCURRENCY
        return ANONYMOUS_MAX_REQUESTS_PER_SECOND, ANONYMOUS_MAX_CONCURRENCY

    @classmethod
    def rebuilt_with(
        cls, settings: "DataCiteSettings", **overrides: Any
    ) -> "DataCiteSettings":
        """Rebuild ``settings`` with credential overrides applied.

        Only fields the caller set explicitly survive the rebuild; fields
        the tier validator filled for the previous ``mailto`` state are
        re-derived for the new one.
        """
        old_rps, old_concurrency = cls._tier_defaults(settings.mailto)
        explicit = {
            key: getattr(settings, key)
            for key in settings.model_fields_set
            if not (
                key == "max_requests_per_second"
                and settings.max_requests_per_second == old_rps
            )
            and not (
                key == "max_concurrency" and settings.max_concurrency == old_concurrency
            )
        }
        explicit.update(overrides)
        return cls.model_validate(explicit)

    @model_validator(mode="before")
    @classmethod
    def _fill_tier_defaults(cls, data: Any) -> Any:
        """Derive pacing defaults from whether ``mailto`` is set."""
        if not isinstance(data, dict):
            return data
        data = dict(data)
        raw_mailto = data.get("mailto")
        mailto = raw_mailto if isinstance(raw_mailto, str) else None
        rps, concurrency = cls._tier_defaults(mailto)
        if "max_requests_per_second" not in data:
            data["max_requests_per_second"] = rps
        if "max_concurrency" not in data:
            data["max_concurrency"] = concurrency
        return data
