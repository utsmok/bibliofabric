"""Export adapters that map DBLP publications onto :class:`ExportRecord`."""

from bibliofabric.export.record import ExportAuthor, ExportRecord, WorkType, as_record

from .models import Publication, PublicationRecord

_TYPES: dict[str, WorkType] = {
    "Conference Paper": "conference-paper",
    "Journal Article": "article",
    "Book": "book",
    "Book Chapter": "chapter",
    "Reference Work Entry": "chapter",
    "Informal and Other Publications": "other",
    "Editorship": "other",
    "Proceedings": "other",
}

_RECORD_TYPES: dict[str, WorkType] = {
    "article": "article",
    "inproceedings": "conference-paper",
    "conference": "conference-paper",
    "book": "book",
    "incollection": "chapter",
    "inbook": "chapter",
    "phdthesis": "thesis",
    "mastersthesis": "thesis",
    "proceedings": "other",
    "www": "other",
    "editorship": "other",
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


def _doi_from_links(links: list[str]) -> str | None:
    """The DOI behind the first ``doi.org`` electronic edition link."""
    for link in links:
        if "doi.org/" in link:
            return _doi(link.split("doi.org/", 1)[1])
    return None


@as_record.register
def _(work: Publication) -> ExportRecord:
    """Map one DBLP search hit to an export record."""
    first_page, last_page = _pages(work.pages)
    return ExportRecord(
        title=work.title,
        type=_TYPES.get(work.type or "", "other"),
        authors=tuple(
            ExportAuthor(
                name=author.name,
                orcid=author.orcid,
            )
            for author in work.authors
        ),
        year=work.year,
        venue=work.venue[0] if work.venue else None,
        volume=work.volume,
        first_page=first_page,
        last_page=last_page,
        publisher=work.publisher,
        doi=_doi(work.doi),
        url=work.url,
        source="dblp",
        source_id=work.key,
    )


@as_record.register
def _(work: PublicationRecord) -> ExportRecord:
    """Map one DBLP record page to an export record."""
    first_page, last_page = _pages(work.pages)
    return ExportRecord(
        title=work.title,
        type=_RECORD_TYPES.get(work.pubtype, "other"),
        authors=tuple(
            ExportAuthor(name=author.name, orcid=author.orcid)
            for author in work.authors
        ),
        year=work.year,
        venue=work.journal or work.booktitle,
        volume=work.volume,
        first_page=first_page,
        last_page=last_page,
        publisher=work.publisher,
        doi=_doi_from_links(work.ee),
        url=work.url[0] if work.url else None,
        source="dblp",
        source_id=work.key,
    )
