"""Pydantic models for representing OpenAIRE Organization entities.

Reference: https://graph.openaire.eu/docs/data-model/entities/organization
"""

from pydantic import Field

from bibliofabric import SafeList, SafeStr

from .._helpers import extract_pid_by_scheme
from .base import (
    BaseEntity,
    CodeLabel,
    FundingHierarchy,
    Pid,
    SafeCfHbKeyValue,
    SafeCodeLabel,
)
from .research_product import RelatedRecord

Country = CodeLabel
"""Alias keeping the historical export name; organizations carry ``{code, label}``."""

SafeCountry = SafeCodeLabel


class Organization(BaseEntity):
    """Model representing an OpenAIRE Organization entity.

    Captures names, website, country, persistent identifiers, funding records,
    provenance, and related entity links. Inherits the ``id`` field from
    ``BaseEntity``.
    """

    legal_short_name: SafeStr = Field(default="", alias="legalShortName")
    legal_name: SafeStr = Field(default="", alias="legalName")
    alternative_names: SafeList[str] = Field(
        default_factory=list, alias="alternativeNames"
    )
    website_url: str | None = Field(default=None, alias="websiteUrl")
    country: SafeCountry = Field(default_factory=Country)
    pids: SafeList[Pid] = Field(default_factory=list)
    original_ids: SafeList[str] = Field(default_factory=list, alias="originalIds")
    collected_from: SafeList[SafeCfHbKeyValue] = Field(
        default_factory=list, alias="collectedFrom"
    )
    fundings: SafeList[FundingHierarchy] = Field(default_factory=list)
    links: SafeList[RelatedRecord] = Field(default_factory=list)

    @property
    def ror_id(self) -> str | None:
        return extract_pid_by_scheme(self.pids, "ror")

    @property
    def country_code(self) -> str | None:
        return (
            self.country.code
            if self.country.code and self.country.code != "UNKNOWN"
            else None
        )

    def __str__(self) -> str:
        parts = []
        if self.legal_name:
            parts.append(self.legal_name)
        if self.country_code:
            parts.append(f"({self.country_code})")
        if self.ror_id:
            parts.append(f"ROR:{self.ror_id}")
        return " | ".join(parts) if parts else f"Organization(id={self.id!r})"
