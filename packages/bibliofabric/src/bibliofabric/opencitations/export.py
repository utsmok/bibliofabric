"""Export adapter that maps OpenCitations Meta rows onto :class:`ExportRecord`."""

from bibliofabric.export.record import ExportAuthor, ExportRecord, WorkType, as_record

from .models import MetadataRecord

_TYPES: dict[str, WorkType] = {
    "journal article": "article",
    "journal-article": "article",
    "article": "article",
    "proceedings article": "conference-paper",
    "proceedings-article": "conference-paper",
    "conference paper": "conference-paper",
    "book chapter": "chapter",
    "book-part": "chapter",
    "book": "book",
    "edited book": "book",
    "monograph": "book",
    "preprint": "preprint",
    "report": "report",
    "report component": "report",
    "thesis": "thesis",
    "dataset": "dataset",
    "peer review": "other",
    "journal": "other",
    "series": "other",
}


def _orcid(person: str) -> str | None:
    """The bare ORCID inside one person string's bracket block, if any."""
    start = person.find("[")
    if start == -1:
        return None
    for token in person[start:].split():
        part = token.lstrip("[").rstrip("]")
        if part.startswith("orcid:"):
            return part.removeprefix("orcid:")
    return None


@as_record.register
def _(work: MetadataRecord) -> ExportRecord:
    """Map one OpenCitations Meta metadata row to an export record."""
    doi = next(
        (
            identifier.value.lower()
            for identifier in work.identifiers
            if identifier.scheme == "doi"
        ),
        None,
    )
    pmid = next(
        (
            identifier.value
            for identifier in work.identifiers
            if identifier.scheme == "pmid"
        ),
        None,
    )
    omid = next(
        (
            identifier.value
            for identifier in work.identifiers
            if identifier.scheme == "omid"
        ),
        None,
    )
    issns = tuple(
        identifier.value
        for identifier in work.identifiers
        if identifier.scheme == "issn"
    )
    isbns = tuple(
        identifier.value
        for identifier in work.identifiers
        if identifier.scheme == "isbn"
    )
    first_page, last_page = None, None
    if work.page and "-" in work.page:
        first_page, last_page = (part.strip() for part in work.page.split("-", 1))
    year_text = work.pub_date[:4]
    return ExportRecord(
        title=work.title or None,
        type=_TYPES.get(work.type.lower(), "other"),
        authors=tuple(
            ExportAuthor(
                name=person.split(" [", 1)[0].strip(),
                family=(
                    person.split(" [", 1)[0].split(", ", 1)[0].strip()
                    if ", " in person
                    else None
                ),
                given=(
                    person.split(" [", 1)[0].split(", ", 1)[1].strip()
                    if ", " in person
                    else None
                ),
                orcid=_orcid(person),
            )
            for person in work.authors
        ),
        year=int(year_text) if year_text.isdigit() else None,
        date=work.pub_date or None,
        venue=work.venue.split("[", 1)[0].strip() or None,
        volume=work.volume or None,
        issue=work.issue or None,
        first_page=first_page,
        last_page=last_page,
        publisher=work.publisher or None,
        doi=doi,
        issns=issns,
        isbns=isbns,
        pmid=pmid,
        source="opencitations",
        source_id=omid or doi,
    )
