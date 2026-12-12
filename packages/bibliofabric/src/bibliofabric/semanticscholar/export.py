"""Export adapter that maps Semantic Scholar papers onto :class:`ExportRecord`."""

from bibliofabric.export.record import ExportAuthor, ExportRecord, WorkType, as_record

from .models import Paper

_PUBLICATION_TYPES: dict[str, WorkType] = {
    "JournalArticle": "article",
    "Conference": "conference-paper",
    "Book": "book",
    "BookChapter": "chapter",
    "Review": "article",
    "ClinicalTrial": "article",
    "LettersAndComments": "article",
    "Dataset": "dataset",
}


def _doi(value: str | None) -> str | None:
    """Normalize one DOI string to its bare lower-case form."""
    if not value:
        return None
    return value.removeprefix("https://doi.org/").lower()


def _pages(value: str | None) -> tuple[str | None, str | None]:
    """Split a page range such as ``1-10`` into its first and last page."""
    if not value or "-" not in value:
        return None, None
    first, last = value.split("-", 1)
    return first.strip(), last.strip()


def _work_type(work: Paper) -> WorkType:
    """Map the publication types, falling back to what the venue suggests."""
    for kind in work.publication_types:
        if kind in _PUBLICATION_TYPES:
            return _PUBLICATION_TYPES[kind]
    return "article" if work.venue else "other"


@as_record.register
def _(work: Paper) -> ExportRecord:
    """Map one Semantic Scholar paper to an export record."""
    external = work.external_ids
    journal = work.journal
    first_page, last_page = _pages(journal.pages if journal else None)
    return ExportRecord(
        title=work.title,
        type=_work_type(work),
        authors=tuple(ExportAuthor(name=author.name or "") for author in work.authors),
        year=work.year,
        date=work.publication_date.isoformat() if work.publication_date else None,
        venue=work.venue
        or (work.publication_venue.name if work.publication_venue else None),
        volume=journal.volume if journal else None,
        first_page=first_page,
        last_page=last_page,
        doi=_doi(external.doi if external else None) or _doi(work.open_access_doi),
        url=work.url,
        pmid=external.pubmed if external else None,
        arxiv_id=external.arxiv if external else None,
        abstract=work.abstract,
        keywords=tuple(work.fields_of_study),
        license=work.open_access_pdf.license if work.open_access_pdf else None,
        references=tuple(paper.paper_id for paper in work.references if paper.paper_id),
        cited_by_count=work.citation_count,
        source="semanticscholar",
        source_id=work.paper_id or (str(work.corpus_id) if work.corpus_id else None),
    )
