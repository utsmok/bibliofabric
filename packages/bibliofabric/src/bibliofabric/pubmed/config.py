"""Settings for the PubMed (NCBI E-utilities) client.

Loaded from environment variables prefixed with ``PUBMED_`` and a ``.env``
file in the working directory.
"""

from typing import Self

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings
from bibliofabric.exceptions import ConfigurationError

#: NCBI allows 3 requests per second without an API key and 10 with one.
#: Keyless callers pace at 3 req/s; configuring ``api_key`` raises the
#: default automatically to 10 req/s unless ``max_requests_per_second`` is
#: set explicitly.
DEFAULT_MAX_REQUESTS_PER_SECOND = 3.0
KEYED_MAX_REQUESTS_PER_SECOND = 10.0
DEFAULT_MAX_CONCURRENCY = 2


class PubmedSettings(BaseApiSettings):
    """PubMed-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings` and sets the
    keyless defaults (3 req/s, concurrency 2). Setting ``api_key`` raises the
    default pace to 10 req/s automatically unless ``max_requests_per_second``
    is set explicitly. ``tool`` and ``email`` identify the application to
    NCBI; ``email`` falls back to ``mailto`` when unset or blank.
    """

    model_config = SettingsConfigDict(
        env_prefix="PUBMED_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)

    api_key: SecretStr | None = Field(default=None, repr=False)
    """NCBI API key, sent as the ``api_key`` query parameter and redacted
    from logs."""

    tool: str | None = "bibliofabric"
    """Value of the ``tool`` query parameter NCBI asks every caller to send."""

    email: str | None = None
    """Value of the ``email`` query parameter NCBI asks every caller to send;
    falls back to ``mailto`` when unset or blank."""

    @model_validator(mode="after")
    def _raise_pace_when_keyed(self) -> Self:
        """Use the keyed pace when an NCBI API key is configured."""
        if (
            "max_requests_per_second" not in self.model_fields_set
            and self.api_key is not None
            and self.api_key.get_secret_value().strip()
        ):
            # object.__setattr__ keeps the field "unset", so a constructor
            # override of ``api_key`` derives the pace again.
            object.__setattr__(
                self, "max_requests_per_second", KEYED_MAX_REQUESTS_PER_SECOND
            )
        return self


def common_params(settings: PubmedSettings) -> dict[str, str]:
    """Return the ``tool``/``email`` contact parameters of ``settings``.

    ``email`` falls back to ``mailto`` when unset or blank, and is omitted
    when both are unset or contain only whitespace.
    """
    params: dict[str, str] = {}
    if settings.tool:
        params["tool"] = settings.tool
    if settings.email and settings.email.strip():
        params["email"] = settings.email
    elif settings.mailto and settings.mailto.strip():
        params["email"] = settings.mailto.strip()
    return params


def pubmed_settings_of(client: object) -> PubmedSettings:
    """Return the :class:`PubmedSettings` a client was built with.

    Raises :class:`bibliofabric.exceptions.ConfigurationError` when the
    client carries foreign settings; only ``PubmedClient`` builds resources,
    so that is a construction bug, not a data condition.
    """
    settings = getattr(client, "_settings", None)
    if not isinstance(settings, PubmedSettings):
        raise ConfigurationError(
            "PubMed resources need PubmedSettings; build the client "
            "through PubmedClient."
        )
    return settings


__all__ = ["PubmedSettings", "common_params", "pubmed_settings_of"]
