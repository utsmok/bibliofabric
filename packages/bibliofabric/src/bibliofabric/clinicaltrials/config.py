"""Settings for the ClinicalTrials.gov API client.

Loaded from environment variables prefixed with ``CLINICALTRIALS_`` and a
``.env`` file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: ClinicalTrials.gov meters about 50 requests per minute per IP address; one
#: request every 2 seconds stays well inside that budget.
DEFAULT_MAX_REQUESTS_PER_SECOND = 0.5
DEFAULT_MAX_CONCURRENCY = 2


class ClinicalTrialsSettings(BaseApiSettings):
    """ClinicalTrials.gov-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``rate_limits``,
    ``user_agent`` and ``mailto`` from
    :class:`bibliofabric.config.BaseApiSettings` and sets defaults of 0.5
    requests per second (one request every 2 seconds) and concurrency 2, so
    the client stays inside the API's budget of about 50 requests per minute
    per IP address. The API needs no credentials; the data is United States
    public domain.
    """

    model_config = SettingsConfigDict(
        env_prefix="CLINICALTRIALS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    uniform_pace_clears_rate_limits = True

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)
