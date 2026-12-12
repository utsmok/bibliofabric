"""Export adapters that map Yiigle articles onto :class:`ExportRecord`."""

import re

from bibliofabric.export.record import ExportAuthor, ExportRecord, as_record

from .models.article import YiigleArticle

#: Yiigle writes the string ``"None"`` into empty text fields.
_NONE = re.compile(r"^(None|null)$")


def _text(value: str) -> str:
    """Return ``value`` unless it is the literal ``None`` string."""
    return "" if _NONE.match(value) else value


@as_record.register
def _(work: YiigleArticle) -> ExportRecord:
    """Map one Yiigle article to an export record.

    Records carry no references, no license, and no ORCID ids, so those
    fields stay unset. The document type (述评, 综述, and so on), the
    column, the access mode, and the read and download counters have no
    export column and ride in ``extra`` next to the English title and
    abstract and the impact factor.
    """
    return ExportRecord(
        title=work.title or None,
        type="article",
        authors=tuple(ExportAuthor(name=name) for name in work.authors),
        year=work.pub_year or None,
        venue=work.journal or None,
        volume=work.volume or None,
        issue=work.issue or None,
        first_page=work.first_page or None,
        last_page=work.last_page or None,
        doi=work.doi.lower() if work.doi else None,
        url=work.landing_url,
        issns=_issn(work),
        abstract=work.abstract or None,
        keywords=tuple(dict.fromkeys(work.keywords)),
        cited_by_count=work.cited_by_count or None,
        source="yiigle",
        source_id=str(work.id),
        extra=_extra(work),
    )


def _issn(work: YiigleArticle) -> tuple[str, ...]:
    """Return the ISSN when the row carries a real one.

    Search rows answer ``null``, and sometimes the literal ``"None"``
    string, for the ISSN slot.
    """
    issn = _text(work.issn)
    return (issn,) if issn else ()


def _extra(work: YiigleArticle) -> dict[str, object]:
    """Carry the fields the export formats have no column for."""
    extra: dict[str, object] = {}
    if work.doc_type:
        extra["doc_type"] = work.doc_type
    if work.column:
        extra["column"] = work.column
    if work.oa_mode:
        extra["oa_mode"] = work.oa_mode
    if work.title_en:
        extra["title_en"] = work.title_en
    if work.abstract_en:
        extra["abstract_en"] = work.abstract_en
    if work.impact_factor is not None:
        extra["impact_factor"] = work.impact_factor
    if work.download_num:
        extra["download_num"] = work.download_num
    if work.read_num:
        extra["read_num"] = work.read_num
    return extra


__all__ = []
