"""Pydantic models for representing OpenAIRE Project entities and related structures.

This module defines the Pydantic model for an OpenAIRE Project,
including nested models for funding details, grants, and H2020 programme
information, based on the OpenAIRE data model documentation.
Reference: https://graph.openaire.eu/docs/data-model/entities/project
"""

from typing import Annotated, Any

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    field_validator,
)

from bibliofabric import SafeList, SafeStr

from .base import (
    BaseEntity,
    CodeLabel,
    FundingHierarchy,
    RelatedRecordHeader,
    SafeCodeLabel,
    SafeFundingHierarchy,
    SafeRelatedRecordHeader,
    TypedPid,
)


class FundingStream(BaseModel):
    """A funding stream: ``{"id", "description"}``."""

    description: SafeStr = ""
    id: str | None = None

    model_config = ConfigDict(extra="allow")


SafeFundingStream = Annotated[
    FundingStream, BeforeValidator(lambda v: FundingStream() if v is None else v)
]


class Funding(BaseModel):
    """Flat funding entry in ``Project.fundings[]``."""

    funding_stream: SafeFundingStream = Field(
        default_factory=FundingStream, alias="fundingStream"
    )
    jurisdiction: str | None = None
    name: SafeStr = ""
    short_name: SafeStr = Field(default="", alias="shortName")

    model_config = ConfigDict(extra="allow")


class Grant(BaseModel):
    """Grant amounts for a project (``Project.granted``)."""

    currency: SafeStr = ""
    funded_amount: float | None = Field(default=None, alias="fundedAmount")
    total_cost: float | None = Field(default=None, alias="totalCost")

    model_config = ConfigDict(extra="allow")


class H2020Programme(BaseModel):
    """An H2020 programme related to a project."""

    code: str | None = None
    description: SafeStr = ""

    model_config = ConfigDict(extra="allow")


class ProjectLink(BaseModel):
    """A related-entity link entry in ``Project.links`` (e.g. participant orgs)."""

    header: SafeRelatedRecordHeader = Field(default_factory=RelatedRecordHeader)
    legalname: SafeStr = ""
    pid: SafeList[TypedPid] = Field(default_factory=list)
    country: SafeCodeLabel = Field(default_factory=CodeLabel)

    model_config = ConfigDict(extra="allow")


SafeGrant = Annotated[Grant, BeforeValidator(lambda v: Grant() if v is None else v)]


class Project(BaseEntity):
    """Model representing an OpenAIRE Project entity.

    Captures identifiers, title, funding, duration, and related metadata.
    Inherits the ``id`` field from ``BaseEntity``.
    """

    original_ids: SafeList[str] = Field(default_factory=list, alias="originalIds")
    code: str | None = None
    acronym: SafeStr = ""
    title: SafeStr = ""
    call_identifier: str | None = Field(default=None, alias="callIdentifier")
    fundings: SafeList[Funding] = Field(default_factory=list)
    funding: SafeFundingHierarchy = Field(default_factory=FundingHierarchy)
    granted: SafeGrant = Field(default_factory=Grant)
    h2020_programmes: SafeList[H2020Programme] = Field(
        default_factory=list, alias="h2020Programmes"
    )
    keywords: SafeList[str] = Field(default_factory=list)
    open_access_mandate_for_dataset: bool | None = Field(
        default=None, alias="openAccessMandateForDataset"
    )
    open_access_mandate_for_publications: bool | None = Field(
        default=None, alias="openAccessMandateForPublications"
    )
    # Dates are kept as strings: parts may be missing or null.
    start_date: str | None = Field(default=None, alias="startDate")
    end_date: str | None = Field(default=None, alias="endDate")
    subjects: SafeList[str] = Field(default_factory=list)
    summary: SafeStr = ""
    website_url: str | None = Field(default=None, alias="websiteUrl")
    links: SafeList[ProjectLink] = Field(default_factory=list)

    @property
    def funder_name(self) -> str | None:
        if self.fundings:
            f = self.fundings[0]
            return f.short_name or f.name or None
        return None

    @property
    def funder_jurisdiction(self) -> str | None:
        if self.fundings:
            return self.fundings[0].jurisdiction
        return None

    @property
    def start_year(self) -> int | None:
        if self.start_date:
            try:
                return int(self.start_date[:4])
            except ValueError:
                return None
        return None

    @property
    def end_year(self) -> int | None:
        if self.end_date:
            try:
                return int(self.end_date[:4])
            except ValueError:
                return None
        return None

    def __str__(self) -> str:
        parts = []
        if self.title:
            parts.append(self.title[:80])
        if self.code:
            parts.append(f"[{self.code}]")
        if self.funder_name:
            parts.append(f"funded by {self.funder_name}")
        return " | ".join(parts) if parts else f"Project(id={self.id!r})"

    @field_validator("keywords", mode="before")
    @classmethod
    def parse_keywords_string(cls, v: Any) -> Any:
        """Split a delimited keyword string (comma or semicolon) into a list."""
        if isinstance(v, str):
            stripped = v.strip()
            if not stripped:
                return []
            for delimiter in (",", ";"):
                if delimiter in stripped:
                    return [
                        part.strip()
                        for part in stripped.split(delimiter)
                        if part.strip()
                    ]
            return [stripped]
        return v
