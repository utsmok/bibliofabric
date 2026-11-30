"""Pydantic models for the Gateway to Research outcome records.

Every outcome record carries the fields of :class:`Outcome`; each type adds
its own fields. Unknown fields are kept, so records validate even when
upstream adds types or fields.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeList

from .common import GtrRecord, Money, _epoch_ms


class ItemList(BaseModel):
    """A string list wrapper (``sectors.item``, ``areas.item``, and friends)."""

    model_config = ConfigDict(extra="allow")

    item: SafeList[str] = Field(default_factory=list)


class Outcome(GtrRecord):
    """One outcome record of any type.

    The per-type subclasses add the fields their records carry. A record of
    one type validates against every other type too, because all fields are
    optional and unknown fields are kept.
    """

    model_config = ConfigDict(extra="allow")

    title: str | None = None
    description: str | None = None


class ArtisticAndCreativeProduct(Outcome):
    """An artistic or creative product outcome."""

    model_config = ConfigDict(extra="allow")

    type: str | None = None
    impact: str | None = None
    year_first_provided: int | None = Field(None, alias="yearFirstProvided")
    supporting_url: str | None = Field(None, alias="supportingUrl")


class Collaboration(Outcome):
    """A collaboration outcome."""

    model_config = ConfigDict(extra="allow")

    parent_organisation: str | None = Field(None, alias="parentOrganisation")
    child_organisation: str | None = Field(None, alias="childOrganisation")
    principal_investigator_contribution: str | None = Field(
        None, alias="principalInvestigatorContribution"
    )
    partner_contribution: str | None = Field(None, alias="partnerContribution")
    impact: str | None = None
    sector: str | None = None
    country: str | None = None
    start: int | None = None
    end: int | None = None
    supporting_url: str | None = Field(None, alias="supportingUrl")


class Dissemination(Outcome):
    """A dissemination outcome."""

    model_config = ConfigDict(extra="allow")

    form: str | None = None
    type_of_presentation: str | None = Field(None, alias="typeOfPresentation")
    primary_audience: str | None = Field(None, alias="primaryAudience")
    geographic_reach: str | None = Field(None, alias="geographicReach")
    years_of_dissemination: str | None = Field(None, alias="yearsOfDissemination")
    part_of_official_scheme: bool | None = Field(None, alias="partOfOfficialScheme")
    results: str | None = None
    impact: str | None = None
    supporting_url: str | None = Field(None, alias="supportingUrl")


class Exploitation(Outcome):
    """An exploitation outcome.

    Upstream serves no dedicated route for this type; the records appear
    only in the merged ``/outcomes`` stream.
    """

    model_config = ConfigDict(extra="allow")


class FurtherFunding(Outcome):
    """A further funding outcome."""

    model_config = ConfigDict(extra="allow")

    amount: Money | None = None
    organisation: str | None = None
    department: str | None = None
    funding_id: str | None = Field(None, alias="fundingId")
    country: str | None = None
    sector: str | None = None
    start: int | None = None
    end: int | None = None
    narrative: str | None = None


class ImpactSummary(Outcome):
    """An impact summary outcome."""

    model_config = ConfigDict(extra="allow")

    summary: str | None = None
    sector: str | None = None
    impact_types: ItemList | None = Field(None, alias="impactTypes")
    beneficiaries: str | None = None
    contribution_method: str | None = Field(None, alias="contributionMethod")
    first_year_of_impact: int | None = Field(None, alias="firstYearOfImpact")


class IntellectualProperty(Outcome):
    """An intellectual property outcome."""

    model_config = ConfigDict(extra="allow")

    type: str | None = None
    protection: str | None = None
    patent_id: str | None = Field(None, alias="patentId")
    patent_url: str | None = Field(None, alias="patentUrl")
    year_protection_granted: int | None = Field(None, alias="yearProtectionGranted")
    licensed: str | None = None
    start: int | None = None
    end: int | None = None
    impact: str | None = None


class KeyFinding(Outcome):
    """A key finding outcome."""

    model_config = ConfigDict(extra="allow")

    exploitation_pathways: str | None = Field(None, alias="exploitationPathways")
    non_academic_uses: str | None = Field(None, alias="nonAcademicUses")
    sectors: ItemList | None = None
    supporting_url: str | None = Field(None, alias="supportingUrl")


class OtherResearchItem(Outcome):
    """An other research item outcome.

    Upstream serves no dedicated route for this type; the records appear
    only in the merged ``/outcomes`` stream.
    """

    model_config = ConfigDict(extra="allow")


class PolicyInfluence(Outcome):
    """A policy influence outcome."""

    model_config = ConfigDict(extra="allow")

    type: str | None = None
    influence: str | None = None
    guideline_title: str | None = Field(None, alias="guidelineTitle")
    geographic_reach: str | None = Field(None, alias="geographicReach")
    areas: ItemList | None = None
    methods: str | None = None
    impact: str | None = None
    supporting_url: str | None = Field(None, alias="supportingUrl")


class Product(Outcome):
    """A product intervention outcome."""

    model_config = ConfigDict(extra="allow")

    type: str | None = None
    stage: str | None = None
    status: str | None = None
    year_development_completed: int | None = Field(
        None, alias="yearDevelopmentCompleted"
    )
    #: upstream serves this as a boolean on some records and as a string on others
    clinical_trial: bool | str | None = Field(None, alias="clinicalTrial")
    ukcrn_isctn_id: str | None = Field(None, alias="ukcrnIsctnId")
    impact: str | None = None
    supporting_url: str | None = Field(None, alias="supportingUrl")


class Publication(Outcome):
    """A publication outcome."""

    model_config = ConfigDict(extra="allow")

    type: str | None = None
    abstract_text: str | None = Field(None, alias="abstractText")
    other_information: str | None = Field(None, alias="otherInformation")
    journal_title: str | None = Field(None, alias="journalTitle")
    date_published: int | None = Field(None, alias="datePublished")
    publication_url: str | None = Field(None, alias="publicationUrl")
    pub_med_id: str | None = Field(None, alias="pubMedId")
    isbn: str | None = None
    issn: str | None = None
    series_number: str | None = Field(None, alias="seriesNumber")
    series_title: str | None = Field(None, alias="seriesTitle")
    sub_title: str | None = Field(None, alias="subTitle")
    volume_title: str | None = Field(None, alias="volumeTitle")
    doi: str | None = None
    volume_number: str | None = Field(None, alias="volumeNumber")
    issue: str | None = None
    total_pages: str | None = Field(None, alias="totalPages")
    edition: str | None = None
    chapter_number: str | None = Field(None, alias="chapterNumber")
    chapter_title: str | None = Field(None, alias="chapterTitle")
    page_reference: str | None = Field(None, alias="pageReference")
    conference_event: str | None = Field(None, alias="conferenceEvent")
    conference_location: str | None = Field(None, alias="conferenceLocation")
    conference_number: str | None = Field(None, alias="conferenceNumber")
    author: str | None = None

    @property
    def date_published_at(self) -> datetime | None:
        """The ``datePublished`` epoch milliseconds as an aware UTC datetime."""
        return _epoch_ms(self.date_published)


class ResearchDatabaseAndModel(Outcome):
    """A research database and model outcome.

    Upstream serves no dedicated route for this type; the records appear
    only in the merged ``/outcomes`` stream.
    """

    model_config = ConfigDict(extra="allow")


class ResearchMaterial(Outcome):
    """A research material outcome."""

    model_config = ConfigDict(extra="allow")

    type: str | None = None
    provided_to_others: bool | None = Field(None, alias="providedToOthers")
    #: upstream serves these yes/no fields as booleans on some records
    software_developed: bool | str | None = Field(None, alias="softwareDeveloped")
    software_open_sourced: bool | str | None = Field(None, alias="softwareOpenSourced")
    year_first_provided: int | None = Field(None, alias="yearFirstProvided")
    impact: str | None = None
    supporting_url: str | None = Field(None, alias="supportingUrl")


class SoftwareAndTechnicalProduct(Outcome):
    """A software or technical product outcome."""

    model_config = ConfigDict(extra="allow")

    type: str | None = None
    impact: str | None = None
    open_source_license: str | None = Field(None, alias="openSourceLicense")
    software_open_sourced: bool | str | None = Field(None, alias="softwareOpenSourced")
    year_first_provided: int | None = Field(None, alias="yearFirstProvided")
    supporting_url: str | None = Field(None, alias="supportingUrl")


class SpinOut(Outcome):
    """A spin out outcome."""

    model_config = ConfigDict(extra="allow")

    company_name: str | None = Field(None, alias="companyName")
    company_description: str | None = Field(None, alias="companyDescription")
    registration_number: str | None = Field(None, alias="registrationNumber")
    website: str | None = None
    year_established: str | None = Field(None, alias="yearEstablished")
    ip_exploited: str | None = Field(None, alias="ipExploited")
    joint_venture: str | None = Field(None, alias="jointVenture")
    impact: str | None = None


__all__ = [
    "ArtisticAndCreativeProduct",
    "Collaboration",
    "Dissemination",
    "Exploitation",
    "FurtherFunding",
    "ImpactSummary",
    "IntellectualProperty",
    "ItemList",
    "KeyFinding",
    "OtherResearchItem",
    "Outcome",
    "PolicyInfluence",
    "Product",
    "Publication",
    "ResearchDatabaseAndModel",
    "ResearchMaterial",
    "SoftwareAndTechnicalProduct",
    "SpinOut",
]
