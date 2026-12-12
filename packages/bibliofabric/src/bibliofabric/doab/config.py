"""Settings for the DOAB client.

Loaded from environment variables prefixed with ``DOAB_`` and a ``.env``
file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings


class DoabSettings(BaseApiSettings):
    """DOAB-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``rate_limits``,
    ``user_agent`` and ``mailto`` from
    :class:`bibliofabric.config.BaseApiSettings`. Public reads need no
    credentials.
    """

    model_config = SettingsConfigDict(
        env_prefix="DOAB_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    apikey: str | None = Field(default=None, repr=False)
    """Optional API key for the REST search.

    Sent as the ``apikey`` query parameter with every REST request. DOAB
    gates the REST API by source address (datacenter addresses answer
    ``403 Your address is not allowed to access this API``); an API key
    for allowed callers is mentioned in the DOAB REST API guides. The
    OAI-PMH endpoint needs no key and answers datacenter addresses.
    """


__all__ = ["DoabSettings"]
