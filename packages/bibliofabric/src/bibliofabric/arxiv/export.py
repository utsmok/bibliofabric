"""Export adapter that maps arXiv entries onto :class:`ExportRecord`."""

from bibliofabric.export.record import ExportAuthor, ExportRecord, as_record

from .models import ArxivEntry


def _doi(value: str | None) -> str | None:
    """Normalize one DOI string to its bare lower-case form."""
    if not value:
        return None
    return value.removeprefix("https://doi.org/").lower()


@as_record.register
def _(work: ArxivEntry) -> ExportRecord:
    """Map one arXiv Atom entry to an export record. Every entry is a preprint."""
    return ExportRecord(
        title=work.title,
        type="preprint",
        authors=tuple(
            ExportAuthor(
                name=author.name or "",
                affiliations=tuple(author.affiliations),
            )
            for author in work.authors
        ),
        year=work.published.year if work.published else None,
        date=work.published.date().isoformat() if work.published else None,
        venue=work.journal_ref,
        doi=_doi(work.doi),
        url=work.pdf_url or work.id,
        arxiv_id=work.arxiv_id,
        abstract=work.summary,
        keywords=tuple(work.categories),
        source="arxiv",
        source_id=work.arxiv_id,
    )
