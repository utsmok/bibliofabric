"""Settings for the PANGAEA client, loaded from the environment or ``.env``."""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

from .dialect import PANGAEA_API_BASE_URL, PANGAEA_OAI_ENDPOINT, PANGAEA_SEARCH_URL

#: PANGAEA publishes no rate limit (its wiki documents none on 2026-12-29).
#: The default keeps the client at two requests a second, the pace the
#: DOI landing and the search index answered without a 429 in the sweep.
DEFAULT_MAX_REQUESTS_PER_SECOND = 2.0
DEFAULT_MAX_CONCURRENCY = 5


class PangaeaSettings(BaseApiSettings):
    """PANGAEA-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings` and sets the
    PANGAEA defaults: 2 requests per second and concurrency 5. The client
    needs no credential. An optional ``token`` (``PANGAEA_TOKEN``) is the
    session token of a PANGAEA login, sent as a bearer token; it opens the
    datasets under moratorium that belong to that account.
    """

    model_config = SettingsConfigDict(
        env_prefix="PANGAEA_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    base_url: str = PANGAEA_API_BASE_URL
    """Base URL of the DOI landing routes."""

    search_url: str = PANGAEA_SEARCH_URL
    """URL of the search index requests are POSTed to."""

    oai_endpoint: str = PANGAEA_OAI_ENDPOINT
    """URL of the OAI-PMH provider."""

    token: str | None = Field(default=None, repr=False)
    """Optional PANGAEA session token, sent as ``Authorization: Bearer``."""

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)


__all__ = ["PangaeaSettings"]
