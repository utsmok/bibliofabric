"""Typed shapes for OpenAlex endpoints that return neither entity nor page.

``GroupByBucket`` is the bucket of a ``group_by`` response,
``AutocompleteResult`` the row of ``/autocomplete``,
``RateLimitStatus`` the body of ``/rate-limit``, ``Link`` the edge of
``/links``, and ``LocationRecord`` the row of ``/locations``.
"""

from decimal import Decimal

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator

from bibliofabric import SafeList, SafeStr

# OpenAlex renamed relationships to link types on 2026-11-14; the old
# ``/relationships/`` id prefix is accepted upstream until 2027-03-01.
_OLD_LINK_TYPE_PREFIX = "https://openalex.org/relationships/"
_NEW_LINK_TYPE_PREFIX = "https://openalex.org/link-types/"


class GroupByBucket(BaseModel):
    """One bucket of a ``group_by`` response.

    Multi-field ``group_by`` (up to three comma-separated fields) nests the
    second and third dimension in ``groups``.
    """

    key: str | int | None = None
    key_display_name: str | None = Field(None, alias="key_display_name")
    count: int
    groups: list["GroupByBucket"] = Field(default_factory=list)

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class AutocompleteResult(BaseModel):
    """One row of a free ``/autocomplete`` (or ``/autocomplete/{entity}``) response."""

    id: str | None = None
    short_id: str | None = None
    display_name: str | None = None
    hint: str | None = None
    cited_by_count: int | None = None
    works_count: int | None = None
    entity_type: str | None = None
    external_id: str | None = None
    filter_key: str | None = None

    model_config = ConfigDict(extra="ignore")


class PerSecondLimits(BaseModel):
    """The per-second request caps of one API key."""

    all_requests: int | None = None
    searches_with_more_than_5_boolean_operators: int | None = None
    filters_with_more_than_10_topic_or_concept_ids: int | None = None
    semantic_search: int | None = None

    model_config = ConfigDict(extra="ignore")


class RateLimitInfo(BaseModel):
    """Budget and rate state of one OpenAlex API key."""

    daily_budget_usd: float | None = None
    daily_used_usd: float | None = None
    daily_remaining_usd: float | None = None
    prepaid_balance_usd: float | None = None
    prepaid_remaining_usd: float | None = None
    prepaid_expires_at: str | None = None
    resets_at: str | None = None
    resets_in_seconds: int | None = None
    per_second_limits: PerSecondLimits | None = None
    endpoint_costs_usd: dict[str, float] | None = None
    credits_limit: int | None = None
    credits_used: int | None = None
    credits_remaining: int | None = None
    onetime_credits_balance: int | None = None
    onetime_credits_remaining: int | None = None
    onetime_credits_expires_at: str | None = None
    credit_costs: dict[str, int] | None = None

    model_config = ConfigDict(extra="ignore")

    @property
    def total_remaining_usd(self) -> float | None:
        """Sum of available daily and prepaid USD balances, or ``None`` if neither is set."""
        if self.daily_remaining_usd is None and self.prepaid_remaining_usd is None:
            return None
        return round(
            (self.daily_remaining_usd or 0.0) + (self.prepaid_remaining_usd or 0.0),
            10,
        )

    @property
    def total_credits_remaining(self) -> int | None:
        """Sum of available recurring and one-time credits, or ``None`` if neither is set."""
        if self.credits_remaining is None and self.onetime_credits_remaining is None:
            return None
        return (self.credits_remaining or 0) + (self.onetime_credits_remaining or 0)

    def remaining_calls(self, endpoint: str = "list") -> int | None:
        """Estimate remaining calls for ``endpoint`` from credits or USD budget.

        Returns ``None`` when budget/cost metadata is missing, the endpoint is
        unknown, or its cost is zero (for example ``"singleton"``).
        """
        credits = self.total_credits_remaining
        if credits is not None and self.credit_costs is not None:
            credit_cost = self.credit_costs.get(endpoint)
            if credit_cost is None:
                return None
            if credit_cost <= 0:
                return None
            return max(0, credits // credit_cost)

        usd = self.total_remaining_usd
        if usd is not None and self.endpoint_costs_usd is not None:
            usd_cost = self.endpoint_costs_usd.get(endpoint)
            if usd_cost is None:
                return None
            if usd_cost <= 0:
                return None
            return max(0, int(Decimal(str(usd)) // Decimal(str(usd_cost))))

        return None

    def can_afford(self, calls: int, endpoint: str = "list") -> bool | None:
        """Return whether ``calls`` requests to ``endpoint`` fit in the budget.

        Returns ``None`` when remaining capacity for ``endpoint`` cannot be
        determined (for example unknown or zero-cost endpoints).
        """
        if calls < 0:
            raise ValueError(f"calls must be non-negative, got {calls}.")
        remaining = self.remaining_calls(endpoint)
        if remaining is None:
            return None
        return remaining >= calls

    def summary(self) -> str:
        """Return a compact human-readable summary of remaining budget and limits."""
        parts: list[str] = []
        usd = self.total_remaining_usd
        if usd is not None:
            parts.append(f"${usd:.4f} USD remaining")
        credits = self.total_credits_remaining
        if credits is not None:
            parts.append(f"{credits:,} credits remaining")
        if self.resets_in_seconds is not None:
            parts.append(f"resets in {self.resets_in_seconds}s")
        if (
            self.per_second_limits is not None
            and self.per_second_limits.all_requests is not None
        ):
            parts.append(f"{self.per_second_limits.all_requests} req/s")
        return "; ".join(parts) if parts else "no rate-limit data"


class RateLimitStatus(BaseModel):
    """The body of ``GET /rate-limit`` (free, costs no credits).

    The echoed ``api_key`` field is ignored on purpose so the secret never
    lands in the model or its ``repr``.
    """

    is_grandfathered: bool | None = None
    rate_limit: RateLimitInfo | None = None

    model_config = ConfigDict(extra="ignore")

    @property
    def total_remaining_usd(self) -> float | None:
        """Pass-through to :attr:`RateLimitInfo.total_remaining_usd`."""
        return self.rate_limit.total_remaining_usd if self.rate_limit else None

    @property
    def total_credits_remaining(self) -> int | None:
        """Pass-through to :attr:`RateLimitInfo.total_credits_remaining`."""
        return self.rate_limit.total_credits_remaining if self.rate_limit else None

    def remaining_calls(self, endpoint: str = "list") -> int | None:
        """Pass-through to :meth:`RateLimitInfo.remaining_calls`."""
        return self.rate_limit.remaining_calls(endpoint) if self.rate_limit else None

    def can_afford(self, calls: int, endpoint: str = "list") -> bool | None:
        """Pass-through to :meth:`RateLimitInfo.can_afford`."""
        return self.rate_limit.can_afford(calls, endpoint) if self.rate_limit else None

    def summary(self) -> str:
        """Pass-through to :meth:`RateLimitInfo.summary`."""
        return self.rate_limit.summary() if self.rate_limit else "no rate-limit data"


class LocationRecordId(BaseModel):
    """One native identifier attached to a location row."""

    id: str | None = None
    namespace: str | None = None
    relationship: str | None = None

    model_config = ConfigDict(extra="ignore")


class LocationRecordUrl(BaseModel):
    """One access URL attached to a location row."""

    url: str | None = None
    content_type: str | None = None

    model_config = ConfigDict(extra="ignore")


class LocationRecord(BaseModel):
    """One row of the ``/locations`` per-copy index.

    Each row is one copy of a work at one source, keyed by namespaced ids
    (``doi:...``, ``pmh:...``, ``pmid:...``, ``mag:...``). ``source_id``,
    ``source_name``, and ``publisher`` are flattened from the row's source.
    """

    id: SafeStr | None = None
    work_id: SafeStr | None = None
    native_id: SafeStr | None = None
    native_id_namespace: SafeStr | None = None
    provenance: SafeStr | None = None
    doi: SafeStr | None = None
    endpoint_id: SafeStr | None = None
    title: SafeStr | None = None
    type: SafeStr | None = None
    raw_type: SafeStr | None = None
    source_id: SafeStr | None = None
    source_name: SafeStr | None = None
    publisher: SafeStr | None = None
    is_oa: bool | None = None
    version: str | None = Field(
        default=None,
        description="Known values: 'publishedVersion', 'acceptedVersion', 'submittedVersion'.",
    )
    license: SafeStr | None = None
    language: SafeStr | None = None
    is_retracted: bool | None = None
    landing_page_url: SafeStr | None = None
    pdf_url: SafeStr | None = None
    ids: SafeList[LocationRecordId] = Field(default_factory=list)
    urls: SafeList[LocationRecordUrl] = Field(default_factory=list)
    merge_key: dict[str, str | None] | None = None
    ingested_at: str | None = None

    model_config = ConfigDict(extra="allow")


class Link(BaseModel):
    """One typed edge of the ``/links`` citation-graph endpoint.

    ``link_type`` is an OpenAlex link-type URL (for example
    ``https://openalex.org/link-types/citation``) labeling how ``origin``
    relates to ``target``. OpenAlex renamed this field from
    ``relationship`` (announced for removal from responses on 2026-12-07); validation
    accepts either name, and old ``/relationships/`` urls are mapped to
    ``/link-types/`` so snapshots from before the rename parse to the
    canonical form.
    """

    origin: SafeStr
    target: SafeStr
    link_type: SafeStr | None = Field(
        None, validation_alias=AliasChoices("link_type", "relationship")
    )

    @field_validator("link_type", mode="before")
    @classmethod
    def _map_old_prefix(cls, value: object) -> object:
        if isinstance(value, str) and value.startswith(_OLD_LINK_TYPE_PREFIX):
            return _NEW_LINK_TYPE_PREFIX + value[len(_OLD_LINK_TYPE_PREFIX) :]
        return value

    model_config = ConfigDict(extra="allow", populate_by_name=True)
