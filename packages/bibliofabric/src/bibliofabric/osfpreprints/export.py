"""Export adapters that map OSF preprints onto :class:`ExportRecord`."""

from typing import Any

from bibliofabric.export.record import ExportAuthor, ExportRecord, WorkType, as_record

from .models import OsfCitation, OsfPreprint


def _doi(value: str | None) -> str | None:
    """Normalize one DOI string to its bare lower-case form."""
    if not value:
        return None
    return value.removeprefix("https://doi.org/").lower()


@as_record.register
def _(work: OsfPreprint) -> ExportRecord:
    """Map one OSF preprint to an export record. Every preprint is a preprint."""
    subjects = [ref.text for group in work.subjects for ref in group if ref.text]
    url = (work.links or {}).get("html")
    return ExportRecord(
        title=work.title,
        type="preprint",
        year=work.date_published.year if work.date_published else None,
        date=work.date_published.date().isoformat() if work.date_published else None,
        doi=_doi(work.doi),
        url=str(url) if url else None,
        abstract=work.description,
        keywords=tuple(dict.fromkeys(work.tags + subjects)),
        license=work.default_license_id,
        source="osfpreprints",
        source_id=work.id,
    )


@as_record.register
def _(work: OsfCitation) -> ExportRecord:
    """Map one OSF citation document (the citation facts of a preprint)."""
    citation_type = work.citation_type
    work_type: WorkType = "book" if citation_type == "book" else "other"
    extra: dict[str, Any] = {"citation_type": citation_type} if citation_type else {}
    return ExportRecord(
        title=work.title,
        type=work_type,
        authors=tuple(
            ExportAuthor(
                name=" ".join(part for part in (author.given, author.family) if part),
                family=author.family,
                given=author.given,
            )
            for author in work.author
        ),
        publisher=work.publisher or None,
        extra=extra,
        source="osfpreprints",
        source_id=work.id,
    )
