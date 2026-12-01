"""Pydantic models for INSPIRE literature records (the ``hep`` schema)."""

from typing import Any

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeList, SafeStr

from .common import (
    Abstract,
    Affiliation,
    Collaboration,
    Doi,
    ExternalSystemId,
    Id,
    InspireCategory,
    InspireHepRecord,
    Keyword,
    Ref,
    Title,
)

_Shared = ConfigDict(extra="allow", populate_by_name=True)


class LiteratureAuthor(BaseModel):
    """One author of a literature record."""

    model_config = _Shared

    full_name: SafeStr | None = None
    first_name: SafeStr | None = None
    last_name: SafeStr | None = None
    ids: SafeList[Id] = []
    affiliations: SafeList[Affiliation] = []
    raw_affiliations: SafeList[dict[str, Any]] = []
    record: Ref | None = None
    curated_relation: bool | None = None
    uuid: str | None = None


class ArxivEprint(BaseModel):
    """One arXiv identifier of a record, with its subject categories."""

    model_config = _Shared

    value: SafeStr | None = None
    categories: SafeList[str] = []


class PublicationInfo(BaseModel):
    """One publication venue of a record (journal, conference proceedings, book)."""

    model_config = _Shared

    journal_title: SafeStr | None = None
    journal_volume: SafeStr | None = None
    journal_issue: SafeStr | None = None
    page_start: SafeStr | None = None
    page_end: SafeStr | None = None
    artid: SafeStr | None = None
    year: int | None = None
    material: SafeStr | None = None
    pubinfo_freetext: SafeStr | None = None
    conference_record: Ref | None = None
    parent_record: Ref | None = None


class LiteratureMetadata(BaseModel):
    """The ``metadata`` block of a literature record.

    Only the documented and commonly used fields are typed; the full ``hep``
    schema is larger, and extra fields stay accessible through ``extra="allow"``.
    """

    model_config = _Shared

    control_number: int | None = None
    titles: SafeList[Title] = []
    abstracts: SafeList[Abstract] = []
    authors: SafeList[LiteratureAuthor] = []
    first_author: LiteratureAuthor | None = None
    collaborations: SafeList[Collaboration] = []
    dois: SafeList[Doi] = []
    arxiv_eprints: SafeList[ArxivEprint] = []
    publication_info: SafeList[PublicationInfo] = []
    inspire_categories: SafeList[InspireCategory] = []
    keywords: SafeList[Keyword] = []
    external_system_identifiers: SafeList[ExternalSystemId] = []
    texkeys: SafeList[str] = []
    document_type: SafeList[str] = []
    publication_type: SafeList[str] = []
    primary_arxiv_category: SafeList[str] = []
    report_numbers: SafeList[dict[str, Any]] = []
    public_notes: SafeList[dict[str, Any]] = []
    title_translations: SafeList[dict[str, Any]] = []
    legacy_version: SafeStr | None = None
    legacy_creation_date: SafeStr | None = None
    preprint_date: SafeStr | None = None
    earliest_date: SafeStr | None = None
    number_of_pages: int | None = None
    author_count: int | None = None
    citation_count: int | None = None
    citation_count_without_self_citations: int | None = None
    citeable: bool | None = None
    refereed: bool | None = None
    curated: bool | None = None
    core: bool | None = None
    withdrawn: bool | None = None


class LiteratureRecord(InspireHepRecord):
    """One INSPIRE literature record."""

    model_config = _Shared

    metadata: LiteratureMetadata | None = None

    @property
    def title(self) -> str | None:
        """The first title, or ``None`` without metadata or titles."""
        if self.metadata is not None and self.metadata.titles:
            return self.metadata.titles[0].title
        return None

    @property
    def arxiv_id(self) -> str | None:
        """The first arXiv identifier, or ``None`` when the record has none."""
        if self.metadata is not None and self.metadata.arxiv_eprints:
            return self.metadata.arxiv_eprints[0].value
        return None


__all__ = [
    "ArxivEprint",
    "LiteratureAuthor",
    "LiteratureMetadata",
    "LiteratureRecord",
    "PublicationInfo",
]
