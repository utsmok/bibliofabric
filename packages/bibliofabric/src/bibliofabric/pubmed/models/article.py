"""Pydantic models of one PubMed record from ``efetch.fcgi`` (XML).

The parser in ``articlexml.py`` turns each ``<PubmedArticle>`` element into a
dict that validates against :class:`PubmedArticle`. Every model keeps keys it
does not declare through ``extra="allow"``.
"""

from pydantic import BaseModel, ConfigDict


class PubDate(BaseModel):
    """A component date (``PubDate``, ``DateCompleted``, and the like)."""

    model_config = ConfigDict(extra="allow")

    year: str | None = None
    month: str | None = None
    day: str | None = None
    medline_date: str | None = None
    """A date range or season the journal printed instead of components."""


class JournalIssue(BaseModel):
    """The issue a journal article appeared in."""

    model_config = ConfigDict(extra="allow")

    cited_medium: str | None = None
    volume: str | None = None
    issue: str | None = None
    pub_date: PubDate | None = None


class Journal(BaseModel):
    """The journal of an article."""

    model_config = ConfigDict(extra="allow")

    issn: str | None = None
    issn_type: str | None = None
    journal_issue: JournalIssue | None = None
    title: str | None = None
    iso_abbreviation: str | None = None


class AuthorIdentifier(BaseModel):
    """One author identifier, for example an ORCID."""

    model_config = ConfigDict(extra="allow")

    source: str | None = None
    value: str | None = None


class Author(BaseModel):
    """One author of an article, or the collective that wrote it."""

    model_config = ConfigDict(extra="allow")

    last_name: str | None = None
    fore_name: str | None = None
    initials: str | None = None
    suffix: str | None = None
    collective_name: str | None = None
    affiliations: list[str] | None = None
    identifiers: list[AuthorIdentifier] | None = None
    valid: bool | None = None
    """Whether NLM considers the name complete (upstream ``ValidYN``)."""


class AbstractSection(BaseModel):
    """One labeled section of an abstract."""

    model_config = ConfigDict(extra="allow")

    label: str | None = None
    nlm_category: str | None = None
    text: str | None = None


class ArticleDate(BaseModel):
    """One dated milestone of the article itself."""

    model_config = ConfigDict(extra="allow")

    date_type: str | None = None
    pub_date: PubDate | None = None


class ELocationId(BaseModel):
    """The electronic location of the article, for example its DOI."""

    model_config = ConfigDict(extra="allow")

    eid_type: str | None = None
    valid: bool | None = None
    value: str | None = None


class MeshDescriptor(BaseModel):
    """The descriptor or qualifier of a MeSH heading."""

    model_config = ConfigDict(extra="allow")

    name: str | None = None
    major_topic: bool | None = None
    """Whether the heading is a major topic of the article."""


class MeshHeading(BaseModel):
    """One MeSH heading of the citation."""

    model_config = ConfigDict(extra="allow")

    descriptor: MeshDescriptor | None = None
    qualifiers: list[MeshDescriptor] | None = None


class Chemical(BaseModel):
    """One substance the article deals with."""

    model_config = ConfigDict(extra="allow")

    registry_number: str | None = None
    name: str | None = None


class Grant(BaseModel):
    """One grant that supported the article."""

    model_config = ConfigDict(extra="allow")

    grant_id: str | None = None
    acronym: str | None = None
    agency: str | None = None
    country: str | None = None


class ArticleIdRef(BaseModel):
    """One identifier inside a reference or the article id list."""

    model_config = ConfigDict(extra="allow")

    id_type: str | None = None
    value: str | None = None


class Reference(BaseModel):
    """One bibliographic reference of the article."""

    model_config = ConfigDict(extra="allow")

    citation: str | None = None
    article_ids: list[ArticleIdRef] | None = None


class PubStatusDateRef(BaseModel):
    """One dated milestone of the publishing history (``PubMedPubDate``)."""

    model_config = ConfigDict(extra="allow")

    pub_status: str | None = None
    pub_date: PubDate | None = None


class Article(BaseModel):
    """The bibliographic article of a citation."""

    model_config = ConfigDict(extra="allow")

    pub_model: str | None = None
    journal: Journal | None = None
    title: str | None = None
    abstract_sections: list[AbstractSection] | None = None
    authors: list[Author] | None = None
    languages: list[str] | None = None
    publication_types: list[str] | None = None
    article_dates: list[ArticleDate] | None = None
    elocation_id: ELocationId | None = None
    pagination: list[str] | None = None


class MedlineCitation(BaseModel):
    """The NLM citation part of a PubMed record."""

    model_config = ConfigDict(extra="allow")

    status: str | None = None
    owner: str | None = None
    indexing_method: str | None = None
    pmid: str | None = None
    date_completed: PubDate | None = None
    date_revised: PubDate | None = None
    article: Article | None = None
    mesh_headings: list[MeshHeading] | None = None
    keywords: list[str] | None = None
    chemicals: list[Chemical] | None = None
    grants: list[Grant] | None = None
    vernacular_title: str | None = None


class PubmedData(BaseModel):
    """The publication and data part of a PubMed record."""

    model_config = ConfigDict(extra="allow")

    article_ids: list[ArticleIdRef] | None = None
    references: list[Reference] | None = None
    history: list[PubStatusDateRef] | None = None
    publication_status: str | None = None


class PubmedArticle(BaseModel):
    """One PubMed record from an ``efetch.fcgi`` answer."""

    model_config = ConfigDict(extra="allow")

    medline_citation: MedlineCitation | None = None
    pubmed_data: PubmedData | None = None

    @property
    def pmid(self) -> str | None:
        """The PubMed id of the record."""
        return self.medline_citation.pmid if self.medline_citation else None

    @property
    def title(self) -> str | None:
        """The article title of the record."""
        if self.medline_citation and self.medline_citation.article:
            return self.medline_citation.article.title
        return None

    @property
    def doi(self) -> str | None:
        """The DOI of the record, from its article id list, when present."""
        if self.pubmed_data is None:
            return None
        for article_id in self.pubmed_data.article_ids or []:
            if article_id.id_type == "doi":
                return article_id.value
        return None

    @property
    def pmcid(self) -> str | None:
        """The PubMed Central id of the record, when deposited."""
        if self.pubmed_data is None:
            return None
        for article_id in self.pubmed_data.article_ids or []:
            if article_id.id_type == "pmc":
                return article_id.value
        return None


__all__ = [
    "AbstractSection",
    "Article",
    "ArticleDate",
    "ArticleIdRef",
    "Author",
    "AuthorIdentifier",
    "Chemical",
    "ELocationId",
    "Grant",
    "Journal",
    "JournalIssue",
    "MedlineCitation",
    "MeshDescriptor",
    "MeshHeading",
    "PubDate",
    "PubStatusDateRef",
    "PubmedArticle",
    "PubmedData",
    "Reference",
]
