"""Export adapters that map CORE works onto :class:`ExportRecord`."""

from datetime import datetime
from typing import Any

from bibliofabric.export.record import ExportAuthor, ExportRecord, WorkType, as_record

from .models import Output, Work

_DOC_TYPES: dict[str, WorkType] = {
    "journal_article": "article",
    "research": "article",
    "proceedings_article": "conference-paper",
    "conference_paper": "conference-paper",
    "book_chapter": "chapter",
    "book": "book",
    "dataset": "dataset",
    "thesis": "thesis",
    "report": "report",
    "lecture": "other",
    "preprint": "preprint",
    "peer_review": "other",
    "project": "other",
    "other": "other",
}


def _doi(value: str | None) -> str | None:
    """Normalize one DOI string to its bare lower-case form."""
    if not value:
        return None
    return value.removeprefix("https://doi.org/").lower()


def _publisher(value: str | dict[str, Any] | None) -> str | None:
    """The publisher name, whether the source sends a string or an object."""
    if isinstance(value, str):
        return value or None
    if isinstance(value, dict):
        name = value.get("name")
        return str(name) if name else None
    return None


def _date_str(value: datetime | None) -> str | None:
    """The date as an ISO string, since export records carry strings."""
    return value.isoformat() if value else None


def _language(value: Any) -> str | None:
    """The language code, whether the source sends a string or an object."""
    if isinstance(value, str):
        return value or None
    if isinstance(value, dict):
        code = value.get("code")
        return str(code) if code else None
    return None


def _work_type(kind: str | list[str] | None) -> WorkType:
    """Map the CORE document type vocabulary to a work type."""
    if isinstance(kind, list):
        kind = kind[0] if kind else ""
    return _DOC_TYPES.get(kind or "", "other")


@as_record.register
def _(work: Work) -> ExportRecord:
    """Map one CORE work record to an export record."""
    pubmed = work.pubmed_id
    if isinstance(pubmed, dict):
        pubmed = None
    journal = work.journals[0] if work.journals else None
    year = work.year_published
    return ExportRecord(
        title=work.title,
        type=_work_type(work.document_type),
        authors=tuple(ExportAuthor(name=author.name or "") for author in work.authors),
        year=year,
        date=_date_str(work.published_date),
        venue=journal.title if journal else None,
        doi=_doi(work.doi),
        url=work.download_url,
        arxiv_id=work.arxiv_id,
        issns=tuple(
            identifier
            for identifier in ((journal.identifiers or []) if journal else [])
            if identifier
        ),
        pmid=str(pubmed) if pubmed is not None else None,
        abstract=work.abstract,
        keywords=tuple((work.field_of_study,) if work.field_of_study else ()),
        language=_language(work.language),
        references=tuple(
            cited
            for cited in (
                reference.doi or reference.raw for reference in work.references
            )
            if cited
        ),
        publisher=_publisher(work.publisher),
        source="core",
        source_id=str(work.id) if work.id else None,
    )


@as_record.register
def _(work: Output) -> ExportRecord:
    """Map one CORE aggregated output to an export record."""
    journal = work.journals[0] if work.journals else None
    year_value = work.year_published
    year = (
        int(year_value)
        if isinstance(year_value, int)
        else int(year_value)
        if year_value and year_value.isdigit()
        else None
    )
    return ExportRecord(
        title=work.title,
        type=_work_type(work.document_type),
        authors=tuple(ExportAuthor(name=author.name or "") for author in work.authors),
        year=year,
        date=_date_str(work.published_date),
        venue=journal.title if journal else None,
        doi=_doi(work.doi),
        url=work.download_url,
        issns=tuple(
            identifier
            for identifier in ((journal.identifiers or []) if journal else [])
            if identifier
        ),
        abstract=work.abstract,
        keywords=tuple(dict.fromkeys(work.tags + work.subjects)),
        language=_language(work.language),
        license=work.license,
        references=tuple(
            cited
            for cited in (
                reference.doi or reference.raw for reference in work.references
            )
            if cited
        ),
        publisher=_publisher(work.publisher),
        source="core",
        source_id=str(work.id) if work.id else None,
    )
