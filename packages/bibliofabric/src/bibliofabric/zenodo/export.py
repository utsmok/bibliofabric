"""Export adapter that maps Zenodo records onto :class:`ExportRecord`."""

from typing import Any

from bibliofabric.export.record import ExportAuthor, ExportRecord, WorkType, as_record

from .models.record import ZenodoRecord, ZenodoRecordMetadata

_RESOURCE_TYPES: dict[str, WorkType] = {
    "publication": "article",
    "dataset": "dataset",
    "software": "software",
    "preprint": "preprint",
    "image": "other",
    "lesson": "other",
    "physical object": "other",
    "workflow": "other",
    "other": "other",
}

_PUBLICATION_TYPES: dict[str, WorkType] = {
    "article": "article",
    "conferencepaper": "conference-paper",
    "book": "book",
    "section": "chapter",
    "thesis": "thesis",
    "report": "report",
    "preprint": "preprint",
}


def _doi(value: str | None) -> str | None:
    """Normalize one DOI string to its bare lower-case form."""
    if not value:
        return None
    return value.removeprefix("https://doi.org/").lower()


def _work_type(metadata: ZenodoRecordMetadata | None) -> WorkType:
    """Map the resource type, and the legacy publication type, to a work type."""
    if metadata is None or metadata.resource_type is None:
        return "other"
    kind = metadata.resource_type.type
    if kind == "publication":
        extra = metadata.model_extra or {}
        legacy = str(extra.get("publication_type") or "")
        return _PUBLICATION_TYPES.get(legacy, "article")
    return _RESOURCE_TYPES.get(kind, "other")


def _person(
    name: str | None, affiliation: str | None = None, orcid: str | None = None
) -> ExportAuthor:
    """Build one author, splitting Zenodo's ``Family, Given`` name order."""
    family = given = None
    if name and ", " in name:
        family, given = (part.strip() for part in name.split(", ", 1))
    return ExportAuthor(
        name=name or "",
        family=family,
        given=given,
        orcid=orcid,
        affiliations=(affiliation,) if affiliation else (),
    )


def _journal(metadata: ZenodoRecordMetadata | None) -> dict[str, Any]:
    """The legacy ``journal`` block of a deposit, when present."""
    if metadata is None:
        return {}
    journal = (metadata.model_extra or {}).get("journal")
    return journal if isinstance(journal, dict) else {}


@as_record.register
def _(work: ZenodoRecord) -> ExportRecord:
    """Map one Zenodo record (search hit or full record) to an export record."""
    metadata = work.metadata
    journal = _journal(metadata)
    year_text = metadata.publication_date if metadata else None
    doi = _doi(work.doi) or _doi(metadata.doi if metadata else None)
    authors = [
        _person(creator.name, creator.affiliation)
        for creator in (metadata.creators if metadata else [])
    ]
    authors.extend(
        _person(contributor.name, contributor.affiliation, contributor.orcid)
        for contributor in (metadata.contributors if metadata else [])
    )
    references = [
        str(related.identifier)
        for related in (metadata.related_identifiers if metadata else [])
        if related.relation in ("references", "cites") and related.identifier
    ]
    return ExportRecord(
        title=work.title or (metadata.title if metadata else None),
        type=_work_type(metadata),
        authors=tuple(authors),
        year=int(year_text[:4]) if year_text and year_text[:4].isdigit() else None,
        date=year_text,
        venue=str(journal["title"]) if journal.get("title") else None,
        volume=str(journal["volume"]) if journal.get("volume") else None,
        issue=str(journal["issue"]) if journal.get("issue") else None,
        first_page=str(journal["pages"]).split("-", 1)[0]
        if journal.get("pages") and "-" in str(journal["pages"])
        else None,
        last_page=str(journal["pages"]).rsplit("-", 1)[-1]
        if journal.get("pages") and "-" in str(journal["pages"])
        else None,
        doi=doi,
        url=work.doi_url,
        issns=tuple((str(journal["issn"]),) if journal.get("issn") else ()),
        isbns=(),
        abstract=metadata.description if metadata else None,
        keywords=tuple(metadata.keywords if metadata else ()),
        language=metadata.language if metadata else None,
        license=metadata.license.id if metadata and metadata.license else None,
        references=tuple(references),
        source="zenodo",
        source_id=str(work.id),
    )
