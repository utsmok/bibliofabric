"""Crossref settings for the Crossref API client."""

from typing import Any, Literal

from pydantic import Field, model_validator
from pydantic_settings import SettingsConfigDict

from bibliofabric.config import BaseApiSettings

Pool = Literal["plus", "polite", "public"]
"""The Crossref credential pool: Metadata Plus, Polite Pool, or Public."""

#: Requests per second per rate class for each pool. The beta data
#: citations route has its own ``datacitations`` class at 3 requests per
#: second for every caller (``x-rate-limit: 3`` with and without ``mailto``
#: on 2026-11-28).
POOL_RATE_LIMITS: dict[Pool, dict[str, float | None]] = {
    "plus": {"single": 50.0, "list": 50.0, "datacitations": 3.0},
    "polite": {"single": 10.0, "list": 3.0, "datacitations": 3.0},
    "public": {"single": 5.0, "list": 1.0, "datacitations": 3.0},
}

#: Maximum concurrent requests for each pool.
POOL_CONCURRENCY: dict[Pool, int] = {"plus": 10, "polite": 3, "public": 1}


def pool_for(mailto: str | None, plus_token: str | None) -> Pool:
    """Return the pool the given credentials select."""
    if plus_token:
        return "plus"
    if mailto:
        return "polite"
    return "public"


class CrossrefSettings(BaseApiSettings):
    """Crossref-specific tunables.

    Loaded from environment variables prefixed with ``CROSSREF_`` (or a
    ``.env`` file): ``CROSSREF_MAILTO`` for the polite pool, and
    ``CROSSREF_PLUS_TOKEN`` for a Metadata Plus key. Generic behavior
    (timeout, retries, pacing) is inherited from
    :class:`bibliofabric.config.BaseApiSettings`.
    """

    model_config = SettingsConfigDict(
        env_prefix="CROSSREF_", env_file=".env", extra="ignore"
    )

    #: The credential pool: ``"plus"`` with a Metadata Plus key, ``"polite"``
    #: with a ``mailto`` address, ``"public"`` otherwise. Derived from
    #: ``plus_token`` and ``mailto`` when not set explicitly; it selects the
    #: defaults for ``rate_limits`` and ``max_concurrency`` below.
    pool: Pool = "public"
    rate_limits: dict[str, float | None] = Field(default_factory=dict)
    """Requests per second per rate class. Left unset, the pool table for the
    derived :attr:`pool` applies."""
    max_requests_per_second: float | None = Field(default=3.0, gt=0)
    max_concurrency: int = Field(default=3, gt=0)
    """Maximum concurrent requests. Left unset, the concurrency for the
    derived :attr:`pool` applies."""

    uniform_pace_clears_rate_limits = True

    #: Contact email; sent as the ``mailto`` query parameter so requests land
    #: in the Crossref polite pool.
    mailto: str | None = None

    #: Metadata Plus key, sent as ``crossref-api-key: Bearer <token>``;
    #: hidden from ``repr()`` so logs and tracebacks do not carry the key.
    plus_token: str | None = Field(default=None, repr=False)

    @classmethod
    def pool_rate_limits(cls, pool: Pool) -> dict[str, float | None]:
        """Return a copy of the rate-limit table for ``pool``."""
        return dict(POOL_RATE_LIMITS[pool])

    @classmethod
    def pool_concurrency(cls, pool: Pool) -> int:
        """Return the concurrency bound for ``pool``."""
        return POOL_CONCURRENCY[pool]

    @classmethod
    def pool_defaults(cls, pool: Pool) -> dict[str, Any]:
        """Return the ``rate_limits``/``max_concurrency`` defaults for ``pool``."""
        return {
            "rate_limits": cls.pool_rate_limits(pool),
            "max_concurrency": cls.pool_concurrency(pool),
        }

    @classmethod
    def rebuilt_with(
        cls, settings: "CrossrefSettings", **overrides: Any
    ) -> "CrossrefSettings":
        """Rebuild ``settings`` with credential overrides applied.

        Only the fields the caller set explicitly survive the rebuild; fields
        the pool validator filled for the old credential set are re-derived
        for the new one. A field is treated as caller-set unless it exactly
        equals the old pool's default (a caller who typed the pool values by
        hand gets the new pool's values, which is the sane reading).
        """
        old_pool = settings.pool or pool_for(settings.mailto, settings.plus_token)
        old_defaults = cls.pool_defaults(old_pool)
        explicit = {
            key: getattr(settings, key)
            for key in settings.model_fields_set
            if key != "pool"
            and not (
                key == "rate_limits"
                and settings.rate_limits == old_defaults["rate_limits"]
            )
            and not (
                key == "max_concurrency"
                and settings.max_concurrency == old_defaults["max_concurrency"]
            )
        }
        explicit.update(overrides)
        return cls(**explicit)

    @classmethod
    def _apply_pool_defaults(cls, data: Any) -> Any:
        """Fill ``pool`` and its pacing defaults before field validation."""
        if not isinstance(data, dict):
            return data
        data = dict(data)
        pool: Pool = data.get("pool") or pool_for(
            data.get("mailto"), data.get("plus_token")
        )
        data["pool"] = pool
        if "rate_limits" not in data and "max_requests_per_second" not in data:
            data["rate_limits"] = cls.pool_rate_limits(pool)
        if "max_concurrency" not in data:
            data["max_concurrency"] = cls.pool_concurrency(pool)
        return data

    @model_validator(mode="before")
    @classmethod
    def _fill_pool_defaults(cls, data: Any) -> Any:
        """Derive ``pool`` from the credentials and apply its pacing defaults."""
        return cls._apply_pool_defaults(data)


def get_settings() -> CrossrefSettings:
    """Return settings loaded from the environment."""
    return CrossrefSettings()
