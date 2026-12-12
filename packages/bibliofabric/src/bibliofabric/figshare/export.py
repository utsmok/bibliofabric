"""Export adapter that maps Figshare articles onto :class:`ExportRecord`."""

from bibliofabric.export.record import ExportAuthor, ExportRecord, WorkType, as_record

from .models import FigshareArticle

_TYPES: dict[str, WorkType] = {
    "dataset": "dataset",
    "paper": "article",
    "preprint": "preprint",
    "journal article": "article",
    "code": "software",
    "software": "software",
    "thesis": "thesis",
    "online resource": "other",
    "fileset": "other",
    "media": "other",
    "figure": "other",
    "poster": "other",
    "presentation": "other",
    "metadata": "other",
    "peer review": "other",
}


def _doi(value: str | None) -> str | None:
    """Normalize one DOI string to its bare lower-case form."""
    if not value:
        return None
    return value.removeprefix("https://doi.org/").lower()


@as_record.register
def _(work: FigshareArticle) -> ExportRecord:
    """Map one Figshare article (an item of any defined type)."""
    posted = work.published_date or (work.timeline.posted if work.timeline else None)
    keywords = tuple(dict.fromkeys(work.keywords + work.tags))
    names: list[str] = []
    for item in work.funding_list:
        if isinstance(item, str):
            continue
        name = item.funder_name or item.title
        if name:
            names.append(name)
    funders = tuple(dict.fromkeys(names))
    return ExportRecord(
        title=work.title,
        type=_TYPES.get((work.defined_type_name or "").lower(), "other"),
        authors=tuple(
            ExportAuthor(
                name=author.full_name or "",
                family=author.last_name,
                given=author.first_name,
                orcid=author.orcid_id,
            )
            for author in work.authors
        ),
        year=posted.year if posted else None,
        date=posted.date().isoformat() if posted else None,
        doi=_doi(work.doi) or _doi(work.resource_doi),
        url=work.figshare_url or work.url_public_html,
        abstract=work.description,
        keywords=keywords,
        license=work.license.name if work.license else None,
        references=tuple(work.references),
        funders=funders,
        source="figshare",
        source_id=str(work.id) if work.id else None,
    )
