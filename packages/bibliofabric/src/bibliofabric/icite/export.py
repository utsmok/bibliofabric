"""Export adapters that map iCite publications onto :class:`ExportRecord`."""

from bibliofabric.export.record import ExportAuthor, ExportRecord, WorkType, as_record

from .models.publication import Publication


def _authors(work: Publication) -> tuple[ExportAuthor, ...]:
    """Map the author list; collective authors carry only ``fullName``."""
    authors: list[ExportAuthor] = []
    for author in work.authors:
        name = author.fullName or author.lastName or author.firstName or ""
        if not name:
            continue
        authors.append(
            ExportAuthor(
                name=name,
                family=author.lastName or None,
                given=author.firstName or None,
            )
        )
    return tuple(authors)


def _metrics(work: Publication) -> dict[str, object]:
    """Carry the citation metrics the export formats have no column for."""
    extra: dict[str, object] = {}
    if work.relative_citation_ratio is not None:
        extra["relative_citation_ratio"] = work.relative_citation_ratio
    if work.nih_percentile is not None:
        extra["nih_percentile"] = work.nih_percentile
    if work.apt is not None:
        extra["apt"] = work.apt
    return extra


@as_record.register
def _(work: Publication) -> ExportRecord:
    """Map one iCite publication to an export record.

    Fields iCite does not carry (volume, issue, pages, abstract, ORCID ids)
    stay unset; a publication with no citations has ``None`` metrics.
    """
    pmid = str(work.pmid) if work.pmid is not None else None
    return ExportRecord(
        title=work.title or None,
        type="article" if work.is_research_article else "other",
        authors=_authors(work),
        year=work.year,
        venue=work.journal or None,
        doi=work.doi.lower() if work.doi else None,
        pmid=pmid,
        references=tuple(str(reference) for reference in work.references),
        cited_by_count=work.citation_count,
        source="icite",
        source_id=pmid,
        extra=_metrics(work),
    )


__all__ = ["WorkType"]
