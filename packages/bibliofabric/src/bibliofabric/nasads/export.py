"""Export adapter that maps NASA ADS docs onto :class:`ExportRecord`."""

from bibliofabric.export.record import ExportAuthor, ExportRecord, WorkType, as_record

from .models import Doc

_DOC_TYPES: dict[str, WorkType] = {
    "article": "article",
    "eprint": "preprint",
    "preprint": "preprint",
    "inproceedings": "conference-paper",
    "proceedings": "conference-paper",
    "phdthesis": "thesis",
    "book": "book",
    "inbook": "chapter",
    "bookchapter": "chapter",
    "techreport": "report",
    "catalog": "other",
    "misc": "other",
}


def _doi(values: list[str]) -> str | None:
    """Normalize the first DOI of a doc to its bare lower-case form."""
    for value in values:
        if value:
            return value.removeprefix("https://doi.org/").lower()
    return None


def _arxiv_id(values: list[str]) -> str | None:
    """The arXiv id from the identifier list, when one carries it."""
    for value in values:
        if value.startswith("arXiv:"):
            return value.split("arXiv:", 1)[1]
    return None


@as_record.register
def _(work: Doc) -> ExportRecord:
    """Map one NASA ADS search doc to an export record."""
    funders = tuple(dict.fromkeys(work.grant_agencies))
    return ExportRecord(
        title=work.title[0] if work.title else None,
        type=_DOC_TYPES.get(work.doctype, "other"),
        authors=tuple(
            ExportAuthor(
                name=name, affiliations=(work.aff[i],) if i < len(work.aff) else ()
            )
            for i, name in enumerate(work.author)
        ),
        year=work.year or None,
        date=work.date or work.pubdate or None,
        venue=work.pub or None,
        venue_abbreviation=work.bibstem[0] if work.bibstem else None,
        volume=work.volume or None,
        issue=work.issue or None,
        first_page=work.page[0] if work.page else None,
        publisher=work.pub or None,
        doi=_doi(work.doi),
        issns=tuple(work.issn),
        isbns=tuple(work.isbn),
        arxiv_id=_arxiv_id(work.identifier),
        abstract=work.abstract or None,
        keywords=tuple(dict.fromkeys(work.keyword)),
        language=work.lang or None,
        references=tuple(work.reference),
        cited_by_count=work.citation_count or None,
        funders=funders,
        source="nasads",
        source_id=work.bibcode or None,
    )
