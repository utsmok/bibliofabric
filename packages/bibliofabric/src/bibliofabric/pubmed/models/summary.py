"""Pydantic models of the E-utilities answers."""

from pydantic import BaseModel, ConfigDict


class Uid(BaseModel):
    """One record identifier of an ``esearch.fcgi`` result."""

    model_config = ConfigDict(extra="allow")

    uid: str
    """The PubMed uid (PMID) the search returned."""


class SummaryAuthor(BaseModel):
    """One author entry of an esummary record."""

    model_config = ConfigDict(extra="allow")

    name: str | None = None
    authtype: str | None = None


class ArticleId(BaseModel):
    """One identifier of an esummary record (``articleids`` entry)."""

    model_config = ConfigDict(extra="allow")

    idtype: str | None = None
    """Identifier kind, for example ``pubmed``, ``doi``, ``pmc``, or ``pmid``."""
    idtypen: int | None = None
    """Numeric code of the identifier kind."""
    value: str | None = None


class PubStatusDate(BaseModel):
    """One date of an esummary record history (``history`` entry)."""

    model_config = ConfigDict(extra="allow")

    pubstatus: str | None = None
    date: str | None = None


class SummaryReference(BaseModel):
    """One structured reference entry of an esummary record.

    Most records carry plain citation strings; some entries arrive as
    objects, for example an erratum note with its own pmid.
    """

    model_config = ConfigDict(extra="allow")

    refsource: str | None = None
    reftype: str | None = None
    pmid: str | int | None = None
    note: str | None = None


class Summary(BaseModel):
    """One document summary of an ``esummary.fcgi`` answer.

    PubMed docsums carry the fields declared below; unknown keys are kept
    on the model through ``extra="allow"``. A summary upstream could not
    build carries only ``uid`` and ``error``; :meth:`SummariesResource.get`
    turns that into :class:`bibliofabric.exceptions.NotFoundError`.
    """

    model_config = ConfigDict(extra="allow")

    uid: str | None = None
    pubdate: str | None = None
    epubdate: str | None = None
    source: str | None = None
    authors: list[SummaryAuthor] | None = None
    lastauthor: str | None = None
    title: str | None = None
    sorttitle: str | None = None
    volume: str | None = None
    issue: str | None = None
    pages: str | None = None
    lang: list[str] | None = None
    nlmuniqueid: str | None = None
    issn: str | None = None
    essn: str | None = None
    pubtype: list[str] | None = None
    recordstatus: str | None = None
    pubstatus: str | None = None
    articleids: list[ArticleId] | None = None
    history: list[PubStatusDate] | None = None
    references: list[str | SummaryReference] | None = None
    """Citation strings; some entries arrive as structured objects."""
    attributes: list[str] | None = None
    pmcrefcount: str | int | None = None
    """The number of free full-text references in PMC; upstream serves it
    as a string or an int depending on the record."""
    fulljournalname: str | None = None
    elocationid: str | None = None
    sortpubdate: str | None = None
    sortfirstauthor: str | None = None
    error: str | None = None
    """The upstream error message when the summary could not be built."""

    @property
    def doi(self) -> str | None:
        """The DOI of the record, from its ``articleids``, when present."""
        for article_id in self.articleids or []:
            if article_id.idtype == "doi":
                return article_id.value
        return None

    @property
    def pmcid(self) -> str | None:
        """The PubMed Central id of the record, when deposited."""
        for article_id in self.articleids or []:
            if article_id.idtype == "pmc":
                return article_id.value
        return None


__all__ = [
    "ArticleId",
    "PubStatusDate",
    "Summary",
    "SummaryAuthor",
    "SummaryReference",
    "Uid",
]
