"""Settings for the MeSH client.

Loaded from environment variables prefixed with ``MESH_`` and a ``.env``
file in the working directory.
"""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

#: The MeSH acceptable use policy caps the SPARQL endpoint at 500 requests
#: per minute per IP address, about 8 per second. The default paces the
#: client at 2 requests per second, well under that cap.
DEFAULT_MAX_REQUESTS_PER_SECOND = 2.0
DEFAULT_MAX_CONCURRENCY = 2


class MeshSettings(BaseApiSettings):
    """MeSH-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings` and sets
    MeSH defaults (2 req/s, concurrency 2). The API needs no credentials.
    """

    model_config = SettingsConfigDict(
        env_prefix="MESH_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    cache_ttl: int = Field(default=2592000, gt=0)
    """Cached GET responses stay fresh for 30 days; registry records change slowly."""

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)
