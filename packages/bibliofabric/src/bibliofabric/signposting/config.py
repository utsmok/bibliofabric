"""Settings for the signposting resolver client.

Loaded from environment variables prefixed with ``SIGNPOSTING_`` and a
``.env`` file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: The documented pace of this client: at most 2 requests per second.
DEFAULT_MAX_REQUESTS_PER_SECOND = 2.0
DEFAULT_MAX_CONCURRENCY = 2

#: Landing pages answer slowly at times; the default timeout is generous.
DEFAULT_TIMEOUT = 60.0


class SignpostingSettings(BaseApiSettings):
    """Signposting resolver client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent``,
    ``mailto`` and ``follow_redirects`` from
    :class:`bibliofabric.config.BaseApiSettings` and sets resolver defaults
    (2 req/s, concurrency 2, timeout 60 s). No credentials exist; the
    resolver talks to public landing pages only.

    The client has no base URL of its own: every landing page URL arrives
    with the call, and ``follow_redirects`` stays ``False`` because the
    client follows redirect hops itself to read each hop's ``Link`` header.
    """

    model_config = SettingsConfigDict(
        env_prefix="SIGNPOSTING_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    timeout: float = Field(default=DEFAULT_TIMEOUT, gt=0)
    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)
