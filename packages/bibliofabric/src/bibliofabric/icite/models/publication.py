"""Pydantic models for iCite publication records."""

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeList, SafeStr


class Author(BaseModel):
    """One author of a publication.

    Collective and consortium authors carry only ``fullName``; personal
    names carry all three parts. iCite gives no ORCID ids.
    """

    firstName: SafeStr | None = None
    lastName: SafeStr | None = None
    fullName: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class Publication(BaseModel):
    """One PubMed record with the iCite citation metrics.

    Every field is optional: iCite omits ``authors`` for records without a
    parsed author list and answers ``null`` for metrics it cannot compute,
    for example the Relative Citation Ratio of a publication with no
    citations yet. Unknown keys stay in ``model_extra``.
    """

    pmid: int | None = None
    title: SafeStr | None = None
    doi: SafeStr | None = None
    year: int | None = None
    journal: SafeStr | None = None
    authors: SafeList[Author] = []
    is_clinical: bool | None = None
    is_research_article: bool | None = None
    citedByClinicalArticle: bool | None = None
    animal: float | None = None
    human: float | None = None
    molecular_cellular: float | None = None
    apt: float | None = None
    citation_count: int | None = None
    citations_per_year: float | None = None
    expected_citations_per_year: float | None = None
    field_citation_rate: float | None = None
    relative_citation_ratio: float | None = None
    nih_percentile: float | None = None
    x_coord: float | None = None
    y_coord: float | None = None
    provisional: bool | None = None
    cited_by: SafeList[int] = []
    cited_by_clin: SafeList[int] = []
    references: SafeList[int] = []
    citedByPmidsByYear: SafeList[dict[str, int]] = []

    model_config = ConfigDict(extra="allow")


__all__ = ["Author", "Publication"]
