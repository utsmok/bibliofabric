"""Export adapter that maps HAL documents onto :class:`ExportRecord`."""

from bibliofabric.export.record import ExportAuthor, ExportRecord, WorkType, as_record

from .models import HalDocument

_DOC_TYPES: dict[str, WorkType] = {
    "art": "article",
    "comm": "conference-paper",
    "proceed": "conference-paper",
    "precin": "conference-paper",
    "couv": "conference-paper",
    "ouv": "book",
    "chap": "chapter",
    "coan": "chapter",
    "these": "thesis",
    "hdr": "thesis",
    "rep": "report",
    "etother": "report",
    "preprint": "preprint",
    "patent": "other",
    "lect": "other",
    "IMG": "other",
    "OTHER": "other",
}


def _doi(value: str) -> str | None:
    """Normalize one DOI string to its bare lower-case form."""
    if not value:
        return None
    return value.removeprefix("https://doi.org/").lower()


@as_record.register
def _(work: HalDocument) -> ExportRecord:
    """Map one HAL document (search hit or full document) to an export record."""
    authors = []
    for index, name in enumerate(work.authors):
        orcid = work.author_orcid[index] if index < len(work.author_orcid) else ""
        authors.append(
            ExportAuthor(
                name=name,
                family=(
                    work.author_last_names[index]
                    if index < len(work.author_last_names)
                    else ""
                ),
                given=(
                    work.author_first_names[index]
                    if index < len(work.author_first_names)
                    else ""
                ),
                orcid=orcid or None,
            )
        )
    issns = tuple(issn for issn in (work.journal_issn, work.journal_eissn) if issn)
    first_page, last_page = None, None
    if work.pages and "-" in work.pages:
        first_page, last_page = (part.strip() for part in work.pages.split("-", 1))
    year = work.publication_year or work.produced_year
    date = work.publication_date or work.produced_date
    return ExportRecord(
        title=work.main_title or work.label,
        type=_DOC_TYPES.get(work.doc_type, "other"),
        authors=tuple(authors),
        year=year or None,
        date=date or None,
        venue=work.journal_title,
        volume=work.volume,
        first_page=first_page,
        last_page=last_page,
        publisher=work.journal_publisher,
        doi=_doi(work.doi),
        url=work.uri or None,
        issns=issns,
        abstract=work.first_abstract or None,
        keywords=tuple(work.keywords),
        language=work.language[0] if work.language else None,
        license=work.file_licenses[0] if work.file_licenses else None,
        source="hal",
        source_id=work.hal_id or work.docid,
    )
