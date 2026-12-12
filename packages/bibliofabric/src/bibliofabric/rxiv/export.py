"""Export adapters that map bioRxiv and medRxiv records onto :class:`ExportRecord`."""

from bibliofabric.export.record import ExportAuthor, ExportRecord, as_record

from .models import Preprint, PublishedArticle


def _doi(value: str | None) -> str | None:
    """Normalize one DOI string to its bare lower-case form."""
    if not value:
        return None
    return value.removeprefix("https://doi.org/").lower()


def _names(value: str | None) -> tuple[ExportAuthor, ...]:
    """Split the ``Family, G.`` name string into one author per name."""
    if not value:
        return ()
    return tuple(
        ExportAuthor(name=name.strip()) for name in value.split(";") if name.strip()
    )


@as_record.register
def _(work: Preprint) -> ExportRecord:
    """Map one bioRxiv or medRxiv preprint to an export record."""
    return ExportRecord(
        title=work.title,
        type="preprint",
        authors=_names(work.authors),
        year=work.date.year if work.date else None,
        date=work.date.isoformat() if work.date else None,
        doi=_doi(work.doi),
        abstract=work.abstract,
        keywords=tuple((work.category,) if work.category else ()),
        license=work.license,
        funders=tuple(funder.name for funder in work.funder if funder.name),
        source="rxiv",
        source_id=_doi(work.doi),
    )


@as_record.register
def _(work: PublishedArticle) -> ExportRecord:
    """Map one published-article record (the journal version of a preprint)."""
    doi = _doi(work.published_doi) or _doi(work.biorxiv_doi)
    return ExportRecord(
        title=work.preprint_title,
        type="article",
        authors=_names(work.preprint_authors),
        year=work.published_date.year if work.published_date else None,
        date=work.published_date.isoformat() if work.published_date else None,
        venue=work.published_journal,
        doi=doi,
        abstract=work.preprint_abstract,
        keywords=tuple((work.preprint_category,) if work.preprint_category else ()),
        source="rxiv",
        source_id=doi or _doi(work.preprint_doi),
    )
