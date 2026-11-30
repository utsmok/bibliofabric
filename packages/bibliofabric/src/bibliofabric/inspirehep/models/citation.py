"""Pydantic models for the citation summaries of ``/literature/{id}/citations``."""

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeList, SafeStr

from .literature import LiteratureAuthor, Title

_Shared = ConfigDict(extra="allow", populate_by_name=True)


class CitationSummary(BaseModel):
    """One record that cites a literature record, as the citations route
    summarizes it."""

    model_config = _Shared

    control_number: int | None = None
    titles: SafeList[Title] = []
    earliest_date: SafeStr | None = None
    authors: SafeList[LiteratureAuthor] = []

    @property
    def title(self) -> str | None:
        """The first title, or ``None`` without titles."""
        return self.titles[0].title if self.titles else None


class CitationsPage(BaseModel):
    """The body of ``GET /literature/{id}/citations``.

    The route wraps its records in ``metadata`` instead of the ``hits``
    envelope the search routes use; ``citation_count`` is the citing record's
    total, not this page's size.
    """

    model_config = _Shared

    citations: SafeList[CitationSummary] = []
    citation_count: int | None = None


__all__ = ["CitationSummary", "CitationsPage"]
