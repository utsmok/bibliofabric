"""Settings for the JCT client.

Loaded from environment variables prefixed with ``JCT_`` and a ``.env``
file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: Google throttles bursts of published-CSV fetches; journal-browser's
#: harvest paces the same load at one request per second with jitter.
#: The client paces uniformly at the same rate (the core limiter has no
#: jitter, the retry wait is jittered instead).
DEFAULT_MAX_REQUESTS_PER_SECOND = 1.0
DEFAULT_MAX_CONCURRENCY = 2


class JctSettings(BaseApiSettings):
    """JCT-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings`. No
    credential exists: the index and the agreement sheets are CC0
    published CSVs that need no key.

    ``follow_redirects`` defaults to ``True`` here (the core default is
    ``False``) because Google answers every published-CSV request with a
    ``307`` redirect to a ``googleusercontent.com`` host that serves the
    body. Without following, a read returns the empty redirect response.
    """

    model_config = SettingsConfigDict(
        env_prefix="JCT_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    follow_redirects: bool = True
    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)
