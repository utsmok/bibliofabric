"""Pydantic models for INSPIRE institution, journal, job, seminar, conference,
experiment, and data records."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeList, SafeStr

from .common import (
    Abstract,
    Affiliation,
    Collaboration,
    Contact,
    Doi,
    ExternalSystemId,
    Id,
    InspireCategory,
    InspireHepRecord,
    Keyword,
    Ref,
    Title,
    Url,
)
from .literature import PublicationInfo

_Shared = ConfigDict(extra="allow", populate_by_name=True)


# --- institutions -------------------------------------------------------


class Address(BaseModel):
    """One postal address or geographic location of an institution or conference."""

    model_config = _Shared

    cities: SafeList[str] = []
    country: SafeStr | None = None
    country_code: SafeStr | None = None
    state: SafeStr | None = None
    postal_code: SafeStr | None = None
    postal_address: SafeList[str] = []
    latitude: float | None = None
    longitude: float | None = None


class NameVariant(BaseModel):
    """One alternate spelling of an institution name."""

    model_config = _Shared

    value: SafeStr | None = None
    source: SafeStr | None = None


class InstitutionMetadata(BaseModel):
    """The ``metadata`` block of an institution record.

    ``icn`` (``ICN`` on the wire) is the canonical institution name INSPIRE
    uses; the current display name also appears there.
    """

    model_config = _Shared

    control_number: int | None = None
    icn: SafeList[str] = Field(default_factory=list, alias="ICN")
    legacy_icn: SafeStr | None = Field(None, alias="legacy_ICN")
    name_variants: SafeList[NameVariant] = []
    addresses: SafeList[Address] = []
    institution_type: SafeList[str] = []
    urls: SafeList[Url] = []
    number_of_papers: int | None = None
    external_system_identifiers: SafeList[ExternalSystemId] = []
    self_ref: Ref | None = Field(None, alias="self")
    legacy_version: SafeStr | None = None
    legacy_creation_date: SafeStr | None = None


class InstitutionRecord(InspireHepRecord):
    """One INSPIRE institution record."""

    model_config = _Shared

    metadata: InstitutionMetadata | None = None

    @property
    def display_name(self) -> str | None:
        """The canonical institution name, or ``None`` without metadata."""
        if self.metadata is not None and self.metadata.icn:
            return self.metadata.icn[0]
        return None


# --- journals -----------------------------------------------------------


class JournalMetadata(BaseModel):
    """The ``metadata`` block of a journal record."""

    model_config = _Shared

    control_number: int | None = None
    journal_title: Title | None = None
    short_title: SafeStr | None = None
    title_variants: SafeList[str] = []
    publisher: SafeList[str] = []
    issn: SafeList[dict[str, Any] | str] = []
    urls: SafeList[Url] = []
    number_of_papers: int | None = None
    self_ref: Ref | None = Field(None, alias="self")
    legacy_version: SafeStr | None = None
    legacy_creation_date: SafeStr | None = None


class JournalRecord(InspireHepRecord):
    """One INSPIRE journal record."""

    model_config = _Shared

    metadata: JournalMetadata | None = None

    @property
    def display_name(self) -> str | None:
        """The journal title, preferring the short form when set."""
        if self.metadata is None:
            return None
        if self.metadata.short_title:
            return self.metadata.short_title
        return (
            self.metadata.journal_title.title if self.metadata.journal_title else None
        )


# --- jobs ---------------------------------------------------------------


class JobInstitution(BaseModel):
    """One institution that offers a job."""

    model_config = _Shared

    value: SafeStr | None = None
    record: Ref | None = None


class JobMetadata(BaseModel):
    """The ``metadata`` block of a job record."""

    model_config = _Shared

    control_number: int | None = None
    position: SafeStr | None = None
    description: SafeStr | None = None
    institutions: SafeList[JobInstitution] = []
    ranks: SafeList[str] = []
    regions: SafeList[str] = []
    status: SafeStr | None = None
    deadline_date: SafeStr | None = None
    closing_date: SafeStr | None = None
    reference_number: SafeStr | None = None
    external_job_identifier: SafeStr | None = None
    arxiv_categories: SafeList[str] = []
    urls: SafeList[Url] = []
    contact_details: SafeList[Contact] = []
    inspire_categories: SafeList[InspireCategory] = []
    self_ref: Ref | None = Field(None, alias="self")


class JobRecord(InspireHepRecord):
    """One INSPIRE job record."""

    model_config = _Shared

    metadata: JobMetadata | None = None


# --- seminars -----------------------------------------------------------


class Speaker(BaseModel):
    """One speaker of a seminar."""

    model_config = _Shared

    name: SafeStr | None = None
    record: Ref | None = None
    affiliations: SafeList[Affiliation] = []


class Series(BaseModel):
    """One conference or seminar series an event belongs to."""

    model_config = _Shared

    name: SafeStr | None = None
    number: int | str | None = None


class SeminarMetadata(BaseModel):
    """The ``metadata`` block of a seminar record."""

    model_config = _Shared

    control_number: int | None = None
    title: Title | None = None
    abstract: Abstract | None = None
    speakers: SafeList[Speaker] = []
    series: SafeList[Series] = []
    timezone: SafeStr | None = None
    start_datetime: SafeStr | None = None
    end_datetime: SafeStr | None = None
    join_urls: SafeList[Url] = []
    material_urls: SafeList[Url] = []
    urls: SafeList[Url] = []
    inspire_categories: SafeList[InspireCategory] = []
    address: Address | None = None
    self_ref: Ref | None = Field(None, alias="self")


class SeminarRecord(InspireHepRecord):
    """One INSPIRE seminar record."""

    model_config = _Shared

    metadata: SeminarMetadata | None = None


# --- conferences --------------------------------------------------------


class Proceedings(BaseModel):
    """One proceedings publication of a conference."""

    model_config = _Shared

    control_number: int | None = None
    publication_info: SafeList[PublicationInfo] = []


class ConferenceMetadata(BaseModel):
    """The ``metadata`` block of a conference record."""

    model_config = _Shared

    control_number: int | None = None
    titles: SafeList[Title] = []
    alternative_titles: SafeList[Title] = []
    acronyms: SafeList[str] = []
    addresses: SafeList[Address] = []
    opening_date: SafeStr | None = None
    closing_date: SafeStr | None = None
    series: SafeList[Series] = []
    cnum: SafeStr | None = None
    urls: SafeList[Url] = []
    contact_details: SafeList[Contact] = []
    short_description: Abstract | None = None
    proceedings: SafeList[Proceedings] = []
    number_of_contributions: int | None = None
    self_ref: Ref | None = Field(None, alias="self")
    legacy_version: SafeStr | None = None
    legacy_creation_date: SafeStr | None = None


class ConferenceRecord(InspireHepRecord):
    """One INSPIRE conference record."""

    model_config = _Shared

    metadata: ConferenceMetadata | None = None

    @property
    def title(self) -> str | None:
        """The first title, or ``None`` without metadata or titles."""
        if self.metadata is not None and self.metadata.titles:
            return self.metadata.titles[0].title
        return None


# --- experiments --------------------------------------------------------


class ExperimentInstitution(BaseModel):
    """One institution that runs an experiment."""

    model_config = _Shared

    value: SafeStr | None = None
    record: Ref | None = None
    curated_relation: bool | None = None


class ExperimentMetadata(BaseModel):
    """The ``metadata`` block of an experiment record."""

    model_config = _Shared

    control_number: int | None = None
    legacy_name: SafeStr | None = None
    long_name: SafeStr | None = None
    description: SafeStr | None = None
    accelerator: dict[str, Any] | None = None
    institutions: SafeList[ExperimentInstitution] = []
    project_type: SafeList[str] = []
    date_started: SafeStr | None = None
    date_approved: SafeStr | None = None
    date_proposed: SafeStr | None = None
    date_completed: SafeStr | None = None
    number_of_papers: int | None = None
    external_system_identifiers: SafeList[ExternalSystemId] = []
    self_ref: Ref | None = Field(None, alias="self")
    legacy_version: SafeStr | None = None
    legacy_creation_date: SafeStr | None = None


class ExperimentRecord(InspireHepRecord):
    """One INSPIRE experiment record."""

    model_config = _Shared

    metadata: ExperimentMetadata | None = None

    @property
    def display_name(self) -> str | None:
        """The experiment name, preferring the long form when set."""
        if self.metadata is None:
            return None
        return self.metadata.long_name or self.metadata.legacy_name


# --- data ---------------------------------------------------------------


class DataAuthor(BaseModel):
    """One author of a data record."""

    model_config = _Shared

    full_name: SafeStr | None = None
    ids: SafeList[Id] = []
    record: Ref | None = None


class RelatedLiterature(BaseModel):
    """One literature record a data record belongs to."""

    model_config = _Shared

    record: Ref | None = None
    doi: Doi | None = None
    title: SafeStr | None = None


class DataMetadata(BaseModel):
    """The ``metadata`` block of a data record (HEPData and similar)."""

    model_config = _Shared

    control_number: int | None = None
    titles: SafeList[Title] = []
    abstracts: SafeList[Abstract] = []
    authors: SafeList[DataAuthor] = []
    collaborations: SafeList[Collaboration] = []
    dois: SafeList[Doi] = []
    keywords: SafeList[Keyword] = []
    literature: SafeList[RelatedLiterature] = []
    citation_count: int | None = None
    citation_count_without_self_citations: int | None = None
    creation_date: SafeStr | None = None
    self_ref: Ref | None = Field(None, alias="self")


class DataRecord(InspireHepRecord):
    """One INSPIRE data record."""

    model_config = _Shared

    metadata: DataMetadata | None = None

    @property
    def title(self) -> str | None:
        """The first title, or ``None`` without metadata or titles."""
        if self.metadata is not None and self.metadata.titles:
            return self.metadata.titles[0].title
        return None


__all__ = [
    "Address",
    "Series",
    "ConferenceMetadata",
    "ConferenceRecord",
    "DataAuthor",
    "DataMetadata",
    "DataRecord",
    "ExperimentInstitution",
    "ExperimentMetadata",
    "ExperimentRecord",
    "InstitutionMetadata",
    "InstitutionRecord",
    "JobInstitution",
    "JobMetadata",
    "JobRecord",
    "JournalMetadata",
    "JournalRecord",
    "NameVariant",
    "Proceedings",
    "RelatedLiterature",
    "SeminarMetadata",
    "SeminarRecord",
    "Speaker",
]
