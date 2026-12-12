"""Export adapter: converts the DOI proxy's ``CslItem`` for the writers.

CSL JSON is an open schema; the model pins the identity fields and lets
every other field through, so the adapter reads ``author``, ``issued``,
``page``, and the rest from the model's extra fields. It maps what the
item carries and never raises on missing fields.
"""

from typing import Any

from bibliofabric.export._util import split_pages
from bibliofabric.export.record import ExportAuthor, ExportRecord, WorkType, as_record

from .models.metadata import CslItem

_TYPES: dict[str, WorkType] = {
    "article-journal": "article",
    "article-magazine": "article",
    "article-newspaper": "article",
    "book": "book",
    "manual": "book",
    "chapter": "chapter",
    "entry": "chapter",
    "entry-encyclopedia": "chapter",
    "paper-conference": "conference-paper",
    "dataset": "dataset",
    "report": "report",
    "thesis": "thesis",
    "software": "software",
    "post": "preprint",
}


def _extra(item: CslItem) -> dict[str, Any]:
    return item.model_extra or {}


def _authors(item: CslItem) -> tuple[ExportAuthor, ...]:
    authors: list[ExportAuthor] = []
    for entry in _extra(item).get("author") or []:
        if not isinstance(entry, dict):
            continue
        family = entry.get("family")
        given = entry.get("given")
        name = entry.get("name")
        authors.append(
            ExportAuthor(
                name=f"{given} {family}".strip()
                if family
                else name or (given or "") or "Unknown",
                family=family,
                given=given,
                orcid=_orcid(entry.get("ORCID")),
            )
        )
    return tuple(authors)


def _issued(item: CslItem) -> tuple[int | None, str | None]:
    issued = _extra(item).get("issued")
    parts = issued.get("date-parts") if isinstance(issued, dict) else None
    first = parts[0] if parts else None
    if not first:
        return None, None
    year = first[0] if first else None
    date = "-".join(str(part) for part in first if part is not None) or None
    return year, date


def _string_list(value: object) -> tuple[str, ...]:
    if isinstance(value, str):
        return (value,) if value else ()
    if isinstance(value, list):
        return tuple(entry for entry in value if isinstance(entry, str) and entry)
    return ()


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
def _(item: CslItem) -> ExportRecord:
    """Map a CSL JSON item to an :class:`ExportRecord`."""
    extra = _extra(item)
    year, date = _issued(item)
    first_page, last_page = split_pages(
        extra.get("page") if isinstance(extra.get("page"), str) else None
    )
    doi = _doi(item.doi)
    return ExportRecord(
        title=item.title,
        type=_TYPES.get(item.type or "", "other"),
        authors=_authors(item),
        year=year,
        date=date,
        venue=item.container_title,
        volume=extra.get("volume") if isinstance(extra.get("volume"), str) else None,
        issue=extra.get("issue") if isinstance(extra.get("issue"), str) else None,
        first_page=first_page,
        last_page=last_page,
        publisher=extra.get("publisher")
        if isinstance(extra.get("publisher"), str)
        else None,
        doi=doi,
        url=item.url,
        issns=_string_list(extra.get("ISSN")),
        isbns=_string_list(extra.get("ISBN")),
        abstract=extra.get("abstract")
        if isinstance(extra.get("abstract"), str)
        else None,
        keywords=tuple(
            keyword.strip()
            for keyword in (extra.get("keywords") or "").split(";")
            if keyword.strip()
        )
        if isinstance(extra.get("keywords"), str)
        else (),
        language=extra.get("language")
        if isinstance(extra.get("language"), str)
        else None,
        source="doi",
        source_id=doi,
    )
