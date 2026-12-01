"""Settings for the Figshare client.

Loaded from environment variables prefixed with ``FIGSHARE_`` and a
``.env`` file in the working directory.
"""

from pydantic import Field, SecretStr
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: Figshare recommends no more than one request per second and enforces no
#: automatic rate limit. The default pace stays under it.
DEFAULT_MAX_REQUESTS_PER_SECOND = 0.9
DEFAULT_MAX_CONCURRENCY = 4


class FigshareSettings(BaseApiSettings):
    """Figshare-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings` and sets
    Figshare defaults: 0.9 requests per second and concurrency 4, so the
    default pace stays under the one request per second that Figshare asks
    for. Public reads need no credentials; a personal token unlocks private
    item reads and the write routes.
    """

    model_config = SettingsConfigDict(
        env_prefix="FIGSHARE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)
    api_token: SecretStr | None = Field(default=None, repr=False)
    """Optional Figshare personal token.

    Sent as ``Authorization: token``; grants access to private item reads
    and to the write routes, which this client does not wrap. Public reads
    work without it.
    """

    uniform_pace_clears_rate_limits = True
