"""Export adapters that map Wanfang records onto :class:`ExportRecord`."""

from bibliofabric.export.record import ExportAuthor, ExportRecord, WorkType, as_record

from .models.work import WanfangWork


def _work_type(work: WanfangWork) -> WorkType:
    """Map the Wanfang resource type to an export work type."""
    if work.resource_type == "Periodical":
        return "article"
    if work.resource_type == "Thesis":
        return "thesis"
    if work.resource_type == "Conference":
        return "conference-paper"
    return "other"


def _page_span(work: WanfangWork) -> tuple[str | None, str | None]:
    """Split the ``Page`` field into first and last page when it is one."""
    first, sep, last = work.pages.partition("-")
    if sep and first.strip() and last.strip():
        return first.strip(), last.strip()
    return None, None


@as_record.register
def _(work: WanfangWork) -> ExportRecord:
    """Map one Wanfang record to an export record.

    Records carry no references and no ORCID ids, so those fields stay
    unset. The whole ``Page`` string, the funding note, the core-journal
    list, the language, and the open-access flag have no export column
    and ride in ``extra``.
    """
    first_page, last_page = _page_span(work)
    return ExportRecord(
        title=work.title or None,
        type=_work_type(work),
        authors=tuple(ExportAuthor(name=name) for name in work.creator),
        year=work.year,
        venue=work.venue or None,
        volume=work.volume or None,
        issue=work.issue or None,
        first_page=first_page,
        last_page=last_page,
        doi=work.doi.lower() if work.doi else None,
        url=work.url or None,
        issns=(work.issn,) if work.issn else (),
        abstract=work.abstract or None,
        keywords=tuple(dict.fromkeys(work.keywords)),
        cited_by_count=work.cited_by_count,
        source="wanfang",
        source_id=work.id,
        extra=_extra(work),
    )


def _extra(work: WanfangWork) -> dict[str, object]:
    """Carry the fields the export formats have no column for."""
    extra: dict[str, object] = {}
    if work.pages:
        extra["pages"] = work.pages
    if work.fund:
        extra["fund"] = work.fund
    if work.core_journal:
        extra["core_journal"] = list(work.core_journal)
    if work.language:
        extra["language"] = work.language
    if work.is_oa is not None:
        extra["is_oa"] = work.is_oa
    if work.resource_type:
        extra["resource_type"] = work.resource_type
    return extra


__all__ = ["WorkType"]
