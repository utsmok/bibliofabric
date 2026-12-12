"""Export adapters that map NSSD records onto :class:`ExportRecord`."""

import re

from bibliofabric.export.record import ExportAuthor, ExportRecord, WorkType, as_record

from .models.article import NssdArticle


def _work_type(article: NssdArticle) -> WorkType:
    """Map the NSSD record kind to an export work type.

    The ``type`` values are Chinese labels such as 中文期刊文章 (Chinese
    journal article); the first matching substring decides the mapping.
    """
    label = article.article_type
    if "期刊" in label:
        return "article"
    if "学位" in label:
        return "thesis"
    if "会议" in label:
        return "conference-paper"
    if "古籍" in label or "图书" in label:
        return "book"
    return "other"


def _keywords(work: NssdArticle) -> tuple[str, ...]:
    """Return the subject terms, split and deduplicated in order.

    The ``subject`` wire field is one semicolon-joined string; the
    ``subject_auto`` list carries the same terms per indexer, so the list
    is the fallback when ``subject`` is empty. Both may hold several
    semicolon-joined terms per entry.
    """
    source = work.subject or ";".join(work.subject_terms)
    terms = [term.strip() for term in re.split(r"[;；]", source) if term.strip()]
    return tuple(dict.fromkeys(terms))


def _issn(article: NssdArticle) -> tuple[str, ...]:
    """Return the ISSN when it is a real one.

    集刊 (book series) rows carry an ISBN in the ISSN slot.
    """
    if article.issn and article.issn != article.isbn:
        return (article.issn,)
    return ()


@as_record.register
def _(work: NssdArticle) -> ExportRecord:
    """Map one NSSD record to an export record.

    Records carry no citation counts, no references, and no ORCID ids, so
    those fields stay unset. The institutions and the funding note have no
    export column and ride in ``extra`` next to the English title,
    keywords, and abstract.
    """
    return ExportRecord(
        title=work.title or None,
        type=_work_type(work),
        authors=tuple(ExportAuthor(name=name) for name in work.authors),
        year=int(work.years[:4]) if work.years[:4].isdigit() else None,
        date=work.date[:10] or None,
        venue=work.journal or None,
        volume=work.volume or None,
        issue=work.issue or None,
        first_page=work.first_page or None,
        last_page=work.last_page or None,
        doi=work.doi.lower() if work.doi else None,
        url=work.url,
        issns=_issn(work),
        isbns=(work.isbn,) if work.isbn else (),
        abstract=work.abstract or None,
        keywords=_keywords(work),
        source="nssd",
        source_id=work.id,
        extra=_extra(work),
    )


def _extra(work: NssdArticle) -> dict[str, object]:
    """Carry the fields the export formats have no column for."""
    extra: dict[str, object] = {}
    if work.institutions:
        extra["institutions"] = work.institutions
    if work.funding:
        extra["funding"] = work.funding
    if work.title_en:
        extra["title_en"] = work.title_en
    if work.keywords_en:
        extra["keywords_en"] = work.keywords_en
    if work.abstract_en:
        extra["abstract_en"] = work.abstract_en
    if work.classification:
        extra["classification"] = work.classification
    return extra


__all__ = ["WorkType"]
