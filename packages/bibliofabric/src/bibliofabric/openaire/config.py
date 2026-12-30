"""Settings for the OpenAire client, loaded from the environment or ``.env``."""

from pydantic import Field, SecretStr
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

DEFAULT_GRAPH_BASE_URL = "https://api.openaire.eu/graph"
DEFAULT_SCHOLIX_BASE_URL = "https://api.scholexplorer.openaire.eu"
DEFAULT_TOKEN_URL = (
    "https://aai.openaire.eu/auth/realms/openaire/protocol/openid-connect/token"
)
"""OpenAIRE identity-platform (Keycloak) endpoint; the legacy
``https://aai.openaire.eu/oidc/token`` endpoint was retired on 2026-11-02 and
returns 410 Gone."""

ANONYMOUS_MAX_REQUESTS_PER_HOUR = 60
"""Documented Graph API limit without a token (7,200 with one)."""


class OpenAireSettings(BaseApiSettings):
    """Tunable client behavior for the OpenAIRE Graph and Scholexplorer APIs.

    Every field can be set through an environment variable prefixed with
    ``OPENAIRE_`` (for example ``OPENAIRE_CLIENT_ID``) or a ``.env``
    file in the working directory.
    """

    model_config = SettingsConfigDict(
        env_prefix="OPENAIRE_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    base_url: str = DEFAULT_GRAPH_BASE_URL
    scholix_base_url: str = DEFAULT_SCHOLIX_BASE_URL

    # OAuth2 client credentials (registered service) or refresh token. Without
    # credentials the client stays anonymous; partial client credentials raise
    # ConfigurationError.
    client_id: str | None = None
    client_secret: SecretStr | None = Field(default=None, repr=False)
    refresh_token: SecretStr | None = Field(default=None, repr=False)
    token_url: str = DEFAULT_TOKEN_URL

    # OpenAIRE allows 7200 requests per hour with a token and asks callers to
    # send them one after another. Anonymous clients get an hourly cap on top,
    # see ``OpenAireClient``.
    max_requests_per_second: float | None = 2.0
    max_concurrency: int = 1

    # The Scholexplorer host sends no rate-limit headers, so self-throttle.
    scholix_max_requests_per_second: float | None = 1.0
