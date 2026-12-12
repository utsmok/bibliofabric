"""Export adapter that maps BASE documents onto :class:`ExportRecord`."""

from bibliofabric.export.record import ExportAuthor, ExportRecord, WorkType, as_record

from .models import Document

_TYPES: dict[str, WorkType] = {
    "article": "article",
    "journal article": "article",
    "conference paper": "conference-paper",
    "conferenceobject": "conference-paper",
    "conference object": "conference-paper",
    "book": "book",
    "book part": "chapter",
    "bookpart": "chapter",
    "book chapter": "chapter",
    "thesis": "thesis",
    "report": "report",
    "report part": "report",
    "preprint": "preprint",
    "dataset": "dataset",
    "software": "software",
    "lecture": "other",
    "periodical": "other",
    "conference paper not in proceedings": "conference-paper",
}


def _doi(values: list[str] | None) -> str | None:
    """Normalize the first DOI of a document to its bare lower-case form."""
    for value in values or []:
        if value:
            return value.removeprefix("https://doi.org/").lower()
    return None


def _norm(kind: str) -> str:
    """The last segment of one Dublin Core type string, lower cased."""
    return kind.rsplit("/", 1)[-1].rsplit(":", 1)[-1].lower()


def _work_type(work: Document) -> WorkType:
    """Map the Dublin Core type list to a work type."""
    for value in (work.types or []) + (work.type_codes or []):
        if _norm(value) in _TYPES:
            return _TYPES[_norm(value)]
    return "other"


@as_record.register
def _(work: Document) -> ExportRecord:
    """Map one BASE search document to an export record."""
    return ExportRecord(
        title=work.title,
        type=_work_type(work),
        authors=tuple(ExportAuthor(name=name) for name in (work.creator or []) if name),
        year=work.year,
        date=work.date,
        venue=work.source,
        publisher=(work.publisher or [None])[0],
        doi=_doi(work.doi),
        url=work.link,
        issns=tuple(
            identifier
            for identifier in (work.identifier or [])
            if identifier and ":" not in identifier and identifier.isupper() is False
        ),
        abstract=work.description,
        keywords=tuple(work.subject or ()),
        language=(work.language or work.lang or [None])[0],
        license=work.rights,
        source="base",
        source_id=work.id,
    )
