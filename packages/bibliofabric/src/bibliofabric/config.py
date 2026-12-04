"""Client settings shared by bibliofabric-family clients.

Subclass :class:`BaseApiSettings` per API and set ``model_config`` with your
own ``env_prefix`` (for example ``SettingsConfigDict(env_prefix="OPENALEX_",
env_file=".env", extra="ignore")``). Add API-specific fields on the subclass.
"""

import math
from importlib.metadata import PackageNotFoundError, distribution
from typing import Any, ClassVar, Self

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


def resolve_settings[S: BaseApiSettings](
    settings: S | None,
    settings_cls: type[S],
    *,
    mailto: str | None = None,
    **overrides: Any,
) -> S:
    """Resolve a settings instance for a client constructor.

    Uses ``settings`` when given, else builds ``settings_cls()`` from the
    environment. Each keyword override whose value is not ``None`` replaces
    the settings field of the same name via ``model_copy``, so an explicit
    constructor argument always wins over the environment. Settings are
    frozen: the copy is a new instance.
    """
    resolved = settings if settings is not None else settings_cls()
    updates = {
        key: value
        for key, value in {"mailto": mailto, **overrides}.items()
        if value is not None
    }
    if updates:
        data = {name: getattr(resolved, name) for name in type(resolved).model_fields}
        data.update(updates)
        return type(resolved).model_validate(data)
    return resolved


class BaseApiSettings(BaseSettings):
    """Tunable client behavior, loaded from environment variables and ``.env``."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", frozen=True
    )

    uniform_pace_clears_rate_limits: ClassVar[bool] = False
    """Opt-in flag: when ``True``, an explicit ``max_requests_per_second``
    without an explicit ``rate_limits`` clears the per-class map so the
    uniform pace applies to every request class. Clients with default
    per-class caps set this to ``True``."""

    timeout: float = Field(default=30.0, gt=0)
    connect_timeout: float | None = Field(default=None, gt=0)
    """Optional TCP/TLS connect timeout in seconds (``> 0``); defaults to ``timeout``."""
    follow_redirects: bool = False
    """Whether owned ``httpx`` clients follow HTTP 3xx redirects."""
    max_retries: int = Field(default=3, ge=0)
    max_retry_wait: float = Field(default=60.0, ge=0)
    """Upper bound in seconds for the exponential backoff between retries.

    A server-sent ``Retry-After`` is honored exactly, even above this bound.
    """
    max_requests_per_second: float | None = Field(default=None, gt=0)
    """Requests per second of the ``"default"`` rate class."""
    max_concurrency: int = Field(default=10, gt=0)
    rate_limits: dict[str, float | None] = Field(default_factory=dict)
    """Requests per second per rate class.

    The ``"default"`` class comes from :attr:`max_requests_per_second`; keys
    here add further classes (for example ``{"single": 10.0, "list": 3.0}``)
    that a client's overridden ``_rate_class`` assigns per request. Setting a
    class to ``None`` disables pacing for that class. Each class gets its own
    minimum-interval gate; the concurrency bound is shared.
    """
    user_agent: str | None = None
    mailto: str | None = None

    @field_validator(
        "timeout", "connect_timeout", "max_retry_wait", "max_requests_per_second"
    )
    @classmethod
    def _validate_finite_float(cls, value: float | None) -> float | None:
        if value is not None and not math.isfinite(value):
            raise ValueError("must be a finite number")
        return value

    @field_validator("rate_limits")
    @classmethod
    def _validate_rate_limits(
        cls, value: dict[str, float | None]
    ) -> dict[str, float | None]:
        for _rate_class, rate in value.items():
            if rate is not None and (not math.isfinite(rate) or rate <= 0):
                raise ValueError(
                    f"rate_limits[{_rate_class!r}] must be positive and finite or None, "
                    f"got {rate!r}"
                )
        return value

    @model_validator(mode="after")
    def _clear_rate_limits_for_uniform_pace(self) -> Self:
        """Honor an explicit uniform pace when ``rate_limits`` is unset.

        Applies only on classes that set
        ``uniform_pace_clears_rate_limits = True``. Setting
        ``max_requests_per_second`` (including ``None``) without also passing
        ``rate_limits`` clears the per-class map, so every request class falls
        back to the ``"default"`` class and the uniform pace.
        """
        if not type(self).uniform_pace_clears_rate_limits:
            return self
        if (
            "max_requests_per_second" in self.model_fields_set
            and "rate_limits" not in self.model_fields_set
        ):
            object.__setattr__(self, "rate_limits", {})
        return self

    def effective_user_agent(self) -> str:
        """Return ``user_agent`` or the default built from package metadata.

        The default has the form ``<client>/<version> (+<homepage>;
        mailto:<mailto>)``. ``<client>`` is the package that defines the
        settings class, so a bundled client names its subpackage
        (``bibliofabric.openalex``) and the core settings name ``bibliofabric``.
        The version and homepage come from the top-level distribution.
        ``mailto`` is included only when set, and the parenthesized part is
        omitted when neither homepage nor mailto exists.
        """
        if self.user_agent is not None:
            return self.user_agent
        module = type(self).__module__
        package = module.partition(".")[0]
        client = module.rpartition(".")[0] or package
        version = "0.0.0"
        homepage = ""
        try:
            dist = distribution(package)
            version = dist.version
            for entry in dist.metadata.get_all("Project-URL") or []:
                name, _, url = entry.partition(",")
                if name.strip().lower() == "homepage":
                    homepage = url.strip()
                    break
            if not homepage:
                homepage = dist.metadata.get("Home-page") or ""
        except PackageNotFoundError:
            pass
        if homepage or self.mailto:
            inner = "; ".join(
                part
                for part in (homepage, f"mailto:{self.mailto}" if self.mailto else "")
                if part
            )
            return f"{client}/{version} (+{inner})"
        return f"{client}/{version}"


__all__ = ["BaseApiSettings", "resolve_settings"]
