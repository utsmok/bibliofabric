"""Export adapter: converts the Crossref ``Work`` model for the writers.

The adapter maps what the Work model carries and never raises on missing
fields. References keep only entries that assert a DOI; the abstract is
stripped of JATS markup; the first license URL stands for the license.
"""

import re

from bibliofabric.export._util import split_pages
from bibliofabric.export.record import ExportAuthor, ExportRecord, WorkType, as_record
from bibliofabric.export.venue import ExportVenue, as_venue

from .models.base import Contributor, CrossrefDate
from .models.entities import Journal
from .models.work import Work

_TYPES: dict[str, WorkType] = {
    "journal-article": "article",
    "book": "book",
    "book-chapter": "chapter",
    "proceedings-article": "conference-paper",
    "dataset": "dataset",
    "report": "report",
    "dissertation": "thesis",
    "monograph": "book",
    "edited-book": "book",
    "reference-entry": "chapter",
}

_JATS_TAGS = re.compile(r"<[^>]+>")


def _type(work: Work) -> WorkType:
    crossref_type = work.type or ""
    if crossref_type == "posted-content":
        return "preprint" if (work.subtype or "") == "preprint" else "other"
    return _TYPES.get(crossref_type, "other")


def _author(contributor: Contributor) -> ExportAuthor:
    name = contributor.name
    if contributor.family:
        name = f"{contributor.given or ''} {contributor.family}".strip()
    return ExportAuthor(
        name=name or "Unknown",
        family=contributor.family,
        given=contributor.given,
        orcid=_orcid(contributor.orcid),
        affiliations=tuple(
            affiliation.name
            for affiliation in contributor.affiliation
            if affiliation.name
        ),
    )


def _date_parts(date: CrossrefDate | None) -> list[int]:
    if date is None or not date.date_parts or not date.date_parts[0]:
        return []
    return [part for part in date.date_parts[0] if part is not None]


def _doi(value: str | None) -> str | None:
    """Normalize one DOI string to its bare lower-case form."""
    if not value:
        return None
    value = (
        value.removeprefix("https://doi.org/")
        .removeprefix("http://doi.org/")
        .removeprefix("doi:")
    )
    return value.strip().lower() or None


def _orcid(value: str | None) -> str | None:
    """Normalize one ORCID to its bare form."""
    if not value:
        return None
    return (
        value.removeprefix("https://orcid.org/")
        .removeprefix("http://orcid.org/")
        .strip()
        or None
    )


@as_record.register
def _(work: Work) -> ExportRecord:
    """Map a Crossref work to an :class:`ExportRecord`."""
    issued = _date_parts(work.issued) or _date_parts(work.published)
    first_page, last_page = split_pages(work.page)
    first_page = first_page or work.article_number
    return ExportRecord(
        title=work.title[0] if work.title else None,
        type=_type(work),
        authors=tuple(_author(contributor) for contributor in work.author),
        year=issued[0] if issued else None,
        date=work.issued.date_time if work.issued else None,
        venue=work.container_title[0] if work.container_title else None,
        venue_abbreviation=(
            work.short_container_title[0] if work.short_container_title else None
        ),
        volume=work.volume,
        issue=work.issue,
        first_page=first_page,
        last_page=last_page,
        publisher=work.publisher,
        doi=_doi(work.doi),
        url=work.url,
        issns=tuple(work.issn),
        isbns=tuple(work.isbn),
        abstract=(_JATS_TAGS.sub("", work.abstract).strip() if work.abstract else None),
        keywords=tuple(work.subject),
        language=work.language,
        license=work.license[0].url if work.license else None,
        references=tuple(
            bare for bare in (_doi(entry.doi) for entry in work.reference) if bare
        ),
        cited_by_count=work.is_referenced_by_count,
        funders=tuple(funder.name for funder in work.funder if funder.name),
        source="crossref",
        source_id=_doi(work.doi),
    )


@as_venue.register
def _(journal: Journal) -> ExportVenue:
    """Map a Crossref journal to an :class:`ExportVenue`.

    Crossref lists no ISSN-L and no homepage URL, so both stay ``None``.
    """
    return ExportVenue(
        title=journal.title[0] if journal.title else "Unknown",
        issns=tuple(journal.issn),
        publisher=journal.publisher,
    )
