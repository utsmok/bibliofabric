"""Pydantic models for representing OpenAIRE Data Source entities.

Reference: https://graph.openaire.eu/docs/data-model/entities/data-source
"""

from pydantic import Field

from bibliofabric import SafeList, SafeStr

from .base import (
    BaseEntity,
    CodeLabel,
    Pid,
    SafeCfHbKeyValue,
    SafeCodeLabel,
    SafePid,
)
from .research_product import Container, RelatedRecord, SafeContainer


class DataSource(BaseEntity):
    """Model representing an OpenAIRE Data Source entity.

    A data source in OpenAIRE can be a repository, journal, aggregator, etc.
    Inherits the ``id`` field from ``BaseEntity``.
    """

    original_ids: SafeList[str] = Field(default_factory=list, alias="originalIds")
    pids: SafeList[Pid] = Field(default_factory=list)
    type: SafePid = Field(default_factory=Pid)
    openaire_compatibility: str | None = Field(
        default=None, alias="openaireCompatibility"
    )
    official_name: SafeStr = Field(default="", alias="officialName")
    english_name: SafeStr = Field(default="", alias="englishName")
    website_url: str | None = Field(default=None, alias="websiteUrl")
    logo_url: str | None = Field(default=None, alias="logoUrl")
    date_of_validation: str | None = Field(default=None, alias="dateOfValidation")
    description: SafeStr = ""
    subjects: SafeList[str] = Field(default_factory=list)
    languages: SafeList[str] = Field(default_factory=list)
    contentTypes: SafeList[str] = Field(default_factory=list)
    releaseStartDate: str | None = None
    releaseEndDate: str | None = None
    accessRights: str | None = None
    uploadRights: str | None = None
    databaseAccessRestriction: str | None = None
    dataUploadRestriction: str | None = None
    versioning: bool | None = None
    citationGuidelineUrl: str | None = None
    pidSystems: str | None = None
    certificates: str | None = None
    policies: SafeList[str] = Field(default_factory=list)
    missionStatementUrl: str | None = None
    journal: SafeContainer = Field(default_factory=Container)
    # Harvesting endpoints (e.g. OAI-PMH base URL), added upstream in 1.5.0.
    endpoints: SafeList[str] = Field(default_factory=list)
    collected_from: SafeList[SafeCfHbKeyValue] = Field(
        default_factory=list, alias="collectedFrom"
    )
    thematic: bool | None = None
    eoscdatasourcetype: SafeCodeLabel = Field(default_factory=CodeLabel)
    jurisdiction: SafeCodeLabel = Field(default_factory=CodeLabel)
    odlanguages: SafeList[str] = Field(default_factory=list)
    openaireCompatibilityId: str | None = None
    links: SafeList[RelatedRecord] = Field(default_factory=list)

    @property
    def type_name(self) -> str | None:
        return self.type.value or None

    def __str__(self) -> str:
        name = self.official_name or self.english_name
        if name:
            return name
        return f"DataSource(id={self.id!r})"
