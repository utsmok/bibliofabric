"""Settings for the OpenAire client, loaded from the environment or ``.env``."""

from typing import Literal, Self

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

OpenAireApiVersion = Literal["v3", "v4"]
"""Supported OpenAIRE Graph API versions for entity search and iteration."""

DEFAULT_GRAPH_BASE_URL = "https://api.openaire.eu/graph"
DEFAULT_SCHOLIX_BASE_URL = "https://api.scholexplorer.openaire.eu"
DEFAULT_TOKEN_URL = (
    "https://aai.openaire.eu/auth/realms/openaire/protocol/openid-connect/token"
)
"""OpenAIRE identity-platform (Keycloak) endpoint; the legacy
``https://aai.openaire.eu/oidc/token`` endpoint was retired on 2026-11-02 and
returns 410 Gone."""

DEFAULT_ANONYMOUS_RPS = 1.0 / 60.0
"""Unauthenticated OpenAIRE API ceiling: 60 requests per rolling hour."""

DEFAULT_AUTHENTICATED_RPS = 2.0
"""Authenticated OpenAIRE API ceiling: 7,200 requests per rolling hour."""

DEFAULT_MAX_CONCURRENCY = 1
"""OpenAIRE instructs callers to send Graph requests sequentially."""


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
    api_version: OpenAireApiVersion = "v4"

    # OAuth2 client credentials (registered service) or refresh token. Without
    # credentials the client stays anonymous; partial client credentials raise
    # ConfigurationError.
    client_id: str | None = None
    client_secret: SecretStr | None = Field(default=None, repr=False)
    refresh_token: SecretStr | None = Field(default=None, repr=False)
    token_url: str = DEFAULT_TOKEN_URL

    # Anonymous callers are limited to 60 requests/hour (1 / 60 req/s) while
    # Bearer-authenticated callers allow 7,200 requests/hour (2.0 req/s).
    # OpenAIRE requests sequential traffic (max_concurrency = 1).
    max_requests_per_second: float | None = Field(default=DEFAULT_ANONYMOUS_RPS, gt=0)
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)

    # The Scholexplorer host sends no rate-limit headers, so self-throttle.
    scholix_max_requests_per_second: float | None = 1.0

    @model_validator(mode="after")
    def _apply_auth_default_pacing(self) -> Self:
        """Select default request pace from configured credentials when unset."""
        if "max_requests_per_second" in self.model_fields_set:
            return self
        has_refresh = bool(
            self.refresh_token is not None and self.refresh_token.get_secret_value()
        )
        has_client_creds = bool(
            self.client_id
            and self.client_secret is not None
            and self.client_secret.get_secret_value()
        )
        if has_refresh or has_client_creds:
            object.__setattr__(
                self, "max_requests_per_second", DEFAULT_AUTHENTICATED_RPS
            )
        return self
