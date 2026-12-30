"""Settings for the DataCite REST API client.

Loaded from environment variables prefixed with ``DATACITE_`` and a
``.env`` file in the working directory.
"""

from typing import Self

from pydantic import Field, model_validator
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: DataCite documents 500 anonymous requests per 5 minutes (1.67 req/s), 1000
#: (3.33 req/s) for callers that put an email address in the ``User-Agent``,
#: and sends no rate-limit headers. Both paces stay just under the budget.
DEFAULT_MAX_REQUESTS_PER_SECOND = 1.5
IDENTIFIED_MAX_REQUESTS_PER_SECOND = 3.0
DEFAULT_MAX_CONCURRENCY = 3


class DataCiteSettings(BaseApiSettings):
    """DataCite-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings` and sets
    DataCite defaults (1.5 req/s, concurrency 3). A ``mailto`` that reaches
    the ``User-Agent`` raises the default to 3 req/s. Public reads need no
    credentials; the client never sends them.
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

    @model_validator(mode="after")
    def _raise_pace_when_identified(self) -> Self:
        """Use the identified pace when DataCite can see the ``mailto``."""
        if (
            "max_requests_per_second" not in self.model_fields_set
            and self.mailto
            and self.mailto.strip()
            # A custom ``user_agent`` may leave the address out.
            and self.mailto in self.effective_user_agent()
        ):
            # object.__setattr__ keeps the field "unset", so a constructor
            # override of ``mailto`` derives the pace again.
            object.__setattr__(
                self, "max_requests_per_second", IDENTIFIED_MAX_REQUESTS_PER_SECOND
            )
        return self
