"""Client settings shared by bibliofabric-family clients.

Subclass :class:`BaseApiSettings` per API and set ``model_config`` with your
own ``env_prefix`` (for example ``SettingsConfigDict(env_prefix="OPENALEX_",
env_file=".env", extra="ignore")``). Add API-specific fields on the subclass.
"""

import math
from collections.abc import Generator
from contextlib import contextmanager
from contextvars import ContextVar
from importlib.metadata import PackageNotFoundError, distribution
from typing import Any, ClassVar, Literal, Self

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from .exceptions import ConfigurationError

_RETRIES_ENABLED: ContextVar[bool] = ContextVar(
    "bibliofabric_retries_enabled", default=True
)


def retries_enabled() -> bool:
    """Return whether automatic HTTP retries are enabled in the current context."""
    return _RETRIES_ENABLED.get()


@contextmanager
def disable_retries() -> Generator[None]:
    """Disable automatic HTTP retries within the ``with`` block.

    Scoped with a :class:`contextvars.ContextVar`, so it applies only to the
    current thread or async task (and any child tasks it spawns) and restores
    the previous state on exit.
    """
    token = _RETRIES_ENABLED.set(False)
    try:
        yield
    finally:
        _RETRIES_ENABLED.reset(token)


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
    the settings field of the same name in a validated copy, so an explicit
    constructor argument always wins over the environment. An override that
    names no settings field raises ``ConfigurationError`` instead of being
    dropped — an override whose value is ``None`` included. Settings are
    frozen: the copy is a new instance, and only the fields that were set
    on ``settings`` or overridden count as explicitly set on it.
    """
    resolved = settings if settings is not None else settings_cls()
    overrides_all = {"mailto": mailto, **overrides}
    fields = type(resolved).model_fields
    unknown = sorted(set(overrides_all) - set(fields))
    if unknown:
        raise ConfigurationError(
            f"Unknown settings for {type(resolved).__name__}: "
            f"{', '.join(unknown)}. Valid settings: "
            f"{', '.join(sorted(fields))}."
        )
    updates = {key: value for key, value in overrides_all.items() if value is not None}
    if updates:
        # Only fields set on ``resolved`` (or overridden) enter the copy, so
        # ``model_fields_set`` keeps saying which values were explicit; the
        # uniform-pace validator of a subclass relies on that.
        data = {name: getattr(resolved, name) for name in resolved.model_fields_set}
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

    A server-sent ``Retry-After`` is honored exactly, even above this bound,
    unless :attr:`max_retry_timeout` bounds the total retry elapsed time.
    """
    max_retry_timeout: float | None = Field(default=None, gt=0)
    """Optional total retry wall-clock budget in seconds (``> 0``).

    When set, retries stop once elapsed time reaches this budget and any single
    backoff or ``Retry-After`` wait is clamped to the remaining budget.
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
    max_requests_per_window: int | None = Field(default=None, gt=0)
    """Request cap of the ``"default"`` rate class per window (``> 0``).

    Set it together with :attr:`window_seconds`; both must be set or both
    must be ``None``. An explicit ``window_limits["default"]`` entry wins.
    """
    window_seconds: float | None = Field(default=None, gt=0)
    """Length of the ``"default"`` class window in seconds (``> 0``).

    The window is fixed and aligned to the class's first request inside it:
    once the cap is reached, :meth:`acquire <bibliofabric.concurrency.Limiter>`
    waits until the window rolls over. Set it together with
    :attr:`max_requests_per_window`.
    """
    window_limits: dict[str, tuple[int, float]] = Field(default_factory=dict)
    """Per-class window caps as ``{class: (max_requests, window_seconds)}``.

    Keys follow the same classes a client's overridden ``_rate_class``
    assigns; a class present only here (not in :attr:`rate_limits`) still
    gets its window, and undeclared classes fall back to a ``"default"``
    entry when one exists. Accounting is in-process only.
    """
    quota_exceeded: Literal["wait", "raise"] = "wait"
    """What the client does when quota headers report the quota exhausted.

    ``"wait"`` (the default) sleeps until the reset reported by the headers;
    ``"raise"`` raises :class:`QuotaExhaustedError
    <bibliofabric.exceptions.QuotaExhaustedError>` immediately. Under both
    policies the client raises when the reset is unreported or when the wait
    would exceed :attr:`max_quota_wait`.
    """
    max_quota_wait: float = Field(default=3600.0, gt=0)
    """Upper bound in seconds for waiting out a quota reset (``> 0``)."""
    shared_pacing: bool = False
    """Whether clients of the same source share one pacing state in this process.

    ``False`` (the default) keeps the previous behavior: every client
    instance paces itself, so two clients of one source can send up to
    twice the upstream allowance. ``True`` makes the client reuse the
    pacing, window, quota, and cooldown state of any other client built
    with the same client class, base URL, credential, and pacing settings
    (rate limits, windows, concurrency, and quota policy). Sharing applies
    per process and, for async clients, per event loop: building shared
    clients on two loops raises :class:`ConfigurationError`.

    Shared clients also wait at one gate per origin and credential before
    each request, so clients of different sources on one host are paced
    together. An origin is a scheme, a host, and a port. The gate runs at
    the slowest :attr:`max_requests_per_second` any registered client
    declares. The gate ignores per-class rates, windows, quota holds, and
    concurrency, which stay with each client's own limiter. A host that
    serves several APIs under one name is paced as one, which is slower
    than needed and never too fast.
    """
    cache_enabled: bool = False
    """Whether successful ``GET`` responses are served from an HTTP cache.

    ``False`` (the default) keeps the previous behavior: every request is
    sent. ``True`` turns caching on with an in-memory cache, or with a
    SQLite cache when :attr:`cache_sqlite_path` is set. A ``cache``
    instance passed to the client constructor wins over this flag.
    """
    cache_ttl: int = Field(default=604800, gt=0)
    """Seconds a cached ``GET`` response stays fresh (``> 0``).

    The default of one week fits record APIs (works, preprints, grants,
    repositories). Clients whose data changes more slowly override the
    default in their settings class (registries use 30 days, citation
    counts use one day), and a value set here, in a constructor keyword, or
    through the environment overrides the class default.
    """
    cache_sqlite_path: str | None = None
    """File path of the SQLite cache used when :attr:`cache_enabled` is set.

    ``None`` (the default) selects the in-memory cache. The file is created
    with mode ``0600`` and its bodies are compressed at rest.
    """
    user_agent: str | None = None
    mailto: str | None = None

    @field_validator(
        "timeout",
        "connect_timeout",
        "max_retry_wait",
        "max_retry_timeout",
        "max_requests_per_second",
        "window_seconds",
        "max_quota_wait",
    )
    @classmethod
    def _validate_finite_float(cls, value: float | None) -> float | None:
        if value is not None and not math.isfinite(value):
            raise ValueError("must be a finite number")
        return value

    @field_validator("cache_sqlite_path")
    @classmethod
    def _validate_cache_sqlite_path(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("cache_sqlite_path must name a file, not be empty")
        return value

    @field_validator("window_limits")
    @classmethod
    def _validate_window_limits(
        cls, value: dict[str, tuple[int, float]]
    ) -> dict[str, tuple[int, float]]:
        for _rate_class, window in value.items():
            cap, span = window
            if cap < 1:
                raise ValueError(
                    f"window_limits[{_rate_class!r}] cap must be at least 1, got {cap!r}"
                )
            if not math.isfinite(span) or span <= 0:
                raise ValueError(
                    f"window_limits[{_rate_class!r}] window must be positive and "
                    f"finite, got {span!r}"
                )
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
    def _pair_default_window_fields(self) -> Self:
        """Require :attr:`max_requests_per_window` and :attr:`window_seconds` together."""
        if (self.max_requests_per_window is None) != (self.window_seconds is None):
            raise ValueError(
                "max_requests_per_window and window_seconds must be set together; "
                f"got max_requests_per_window={self.max_requests_per_window!r} and "
                f"window_seconds={self.window_seconds!r}"
            )
        return self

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


__all__ = [
    "BaseApiSettings",
    "disable_retries",
    "resolve_settings",
    "retries_enabled",
]
