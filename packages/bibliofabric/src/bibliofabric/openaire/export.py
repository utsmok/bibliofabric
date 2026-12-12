"""Export adapters that map OpenAIRE research products onto :class:`ExportRecord`."""

from bibliofabric.export.record import ExportAuthor, ExportRecord, WorkType, as_record

from .models import RelatedRecord, ResearchProduct

_PRODUCT_TYPES: dict[str, WorkType] = {
    "publication": "article",
    "dataset": "dataset",
    "software": "software",
    "other": "other",
}

_RELATED_TYPES: dict[str, WorkType] = {
    "publication": "article",
    "dataset": "dataset",
    "software": "software",
    "other": "other",
}


def _doi(pids: list) -> str | None:
    """The bare lower-case DOI from a PID list, when one carries a DOI."""
    for pid in pids:
        if (pid.scheme or "").lower() == "doi" and pid.value:
            return pid.value.removeprefix("https://doi.org/").lower()
    return None


def _orcid(author) -> str | None:
    """The bare ORCID from one author's PID, when present."""
    pid = author.pid
    if pid and pid.id and (pid.id.scheme or "").lower() == "orcid" and pid.id.value:
        return pid.id.value.removeprefix("https://orcid.org/")
    return None


@as_record.register
def _(work: ResearchProduct) -> ExportRecord:
    """Map one OpenAIRE research product to an export record."""
    container = work.container
    year = (
        int(work.publication_date[:4])
        if work.publication_date and work.publication_date[:4].isdigit()
        else None
    )
    work_type: WorkType = _PRODUCT_TYPES.get(work.type or "", "other")
    funders = tuple(
        dict.fromkeys(project.funder for project in work.projects if project.funder)
    )
    license = next(
        (instance.license for instance in work.instances if instance.license),
        None,
    )
    urls = next((instance.urls for instance in work.instances if instance.urls), ())
    return ExportRecord(
        title=work.main_title or None,
        type=work_type,
        authors=tuple(
            ExportAuthor(
                name=author.full_name or author.name or "",
                family=author.surname or None,
                orcid=_orcid(author),
            )
            for author in work.authors
        ),
        year=year,
        date=work.publication_date,
        venue=container.name or None,
        volume=container.vol or None,
        issue=container.iss or None,
        first_page=container.sp or None,
        last_page=container.ep or None,
        publisher=work.publisher or None,
        doi=_doi(work.pids),
        url=urls[0] if urls else None,
        issns=tuple(
            issn
            for issn in (
                container.issn_printed,
                container.issn_online,
                container.issn_linking,
            )
            if issn
        ),
        abstract=work.descriptions[0] if work.descriptions else None,
        keywords=tuple(
            dict.fromkeys(
                subject.subject.value
                for subject in work.subjects
                if subject.subject and subject.subject.value
            )
        ),
        language=work.language.code or None,
        license=license,
        cited_by_count=(
            work.indicators.citation_impact.citation_count
            if work.indicators.citation_impact.citation_count is not None
            else None
        ),
        funders=funders,
        source="openaire",
        source_id=work.id or None,
    )


@as_record.register
def _(work: RelatedRecord) -> ExportRecord:
    """Map one OpenAIRE related record (a linked work) to an export record."""
    year = (
        int(work.dateofacceptance[:4])
        if work.dateofacceptance and work.dateofacceptance[:4].isdigit()
        else None
    )
    work_type: WorkType = _RELATED_TYPES.get(work.resulttype or "", "other")
    return ExportRecord(
        title=work.title or None,
        type=work_type,
        authors=tuple(ExportAuthor(name=name) for name in work.author if name),
        year=year,
        date=work.dateofacceptance,
        publisher=work.publisher or None,
        doi=_doi(work.pid),
        abstract=work.description or None,
        source="openaire",
        source_id=work.header.relatedIdentifier or None,
    )
