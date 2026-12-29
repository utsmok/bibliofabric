"""Settings for the PMC client, loaded from the environment or ``.env``."""

from pydantic import Field
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings
from bibliofabric.exceptions import ConfigurationError

from .dialect import (
    DEFAULT_IDCONV_BASE_URL,
    DEFAULT_OPENDATA_BASE_URL,
)

#: PMC answered 10 requests per second in fetchpdf's rate table on 2026-12-05,
#: and the ID Converter documents no limit. The default stays at 3, the pace
#: NCBI allows every keyless caller of its other services.
DEFAULT_MAX_REQUESTS_PER_SECOND = 3.0
DEFAULT_MAX_CONCURRENCY = 5

#: Value of the ``tool`` parameter the ID Converter asks every caller to send.
DEFAULT_TOOL = "bibliofabric"


class PmcSettings(BaseApiSettings):
    """PMC-specific client settings.

    Inherits ``timeout``, ``max_retries``, ``max_retry_wait``,
    ``max_requests_per_second``, ``max_concurrency``, ``user_agent`` and
    ``mailto`` from :class:`bibliofabric.config.BaseApiSettings` and sets the
    PMC defaults (3 req/s on each host, concurrency 5). Neither host needs a
    credential. ``tool`` and ``email`` identify the application to the ID
    Converter, which asks for both; ``email`` falls back to ``mailto``.
    """

    model_config = SettingsConfigDict(
        env_prefix="PMC_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    base_url: str = DEFAULT_IDCONV_BASE_URL
    """Base URL of the PMC ID Converter."""

    opendata_base_url: str = DEFAULT_OPENDATA_BASE_URL
    """Base URL of the PMC Open Access Subset Open Data bucket."""

    tool: str = DEFAULT_TOOL
    """Name this client sends in the ``tool`` parameter; no internal spaces."""

    email: str | None = None
    """Contact address this client sends in the ``email`` parameter; the
    ``mailto`` setting is used when this is unset."""

    max_requests_per_second: float | None = Field(
        default=DEFAULT_MAX_REQUESTS_PER_SECOND, gt=0
    )
    max_concurrency: int = Field(default=DEFAULT_MAX_CONCURRENCY, gt=0)


def contact_params(settings: PmcSettings) -> dict[str, str]:
    """Return the ``tool`` and ``email`` parameters of ``settings``.

    ``email`` is left out when neither ``email`` nor ``mailto`` is set; the
    converter then reports a warning in ``request.warnings`` instead of
    refusing the request.
    """
    params = {"tool": settings.tool.strip()}
    email = settings.email or settings.mailto
    if email:
        params["email"] = email.strip()
    return params


def pmc_settings_of(client: object) -> PmcSettings:
    """Return the :class:`PmcSettings` a client was built with.

    Raises:
        ConfigurationError: The client carries foreign settings; only
            ``PmcClient`` builds resources, so that is a construction bug.
    """
    settings = getattr(client, "settings", None)
    if not isinstance(settings, PmcSettings):
        raise ConfigurationError(
            "PMC resources need PmcSettings; build the client through PmcClient."
        )
    return settings


__all__ = ["PmcSettings", "contact_params", "pmc_settings_of"]
