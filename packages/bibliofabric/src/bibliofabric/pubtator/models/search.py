"""Pydantic models of the PubTator 3 search route."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import SafeList

_SharedConfig = ConfigDict(extra="allow", populate_by_name=True)


class SearchCitations(BaseModel):
    """Ready-made citation strings of one search hit.

    Additional citation styles, when upstream adds them, survive through
    ``extra="allow"``.
    """

    model_config = _SharedConfig

    nlm: str | None = Field(default=None, alias="NLM")
    bibtex: str | None = Field(default=None, alias="BibTeX")


class SearchDocument(BaseModel):
    """One publication hit of ``/search/``.

    The publication metadata arrives under ``meta_*`` keys (volume, issue,
    pages, publication year) that stay available through ``extra="allow"``;
    ``score`` is the upstream relevance score of the hit.
    """

    model_config = _SharedConfig

    id: str | None = Field(default=None, alias="_id")
    """The PMID of the hit, as a string."""
    pmid: int | None = None
    pmcid: str | None = None
    title: str | None = None
    journal: str | None = None
    authors: SafeList[str] = []
    date: datetime | None = None
    doi: str | None = None
    score: float | None = None
    text_hl: str | None = None
    """The title with entity mentions marked: ``<m>`` tags around query
    words and ``@TYPE_name`` keys in place of recognized entities."""
    citations: SearchCitations | None = None


__all__ = ["SearchCitations", "SearchDocument"]
