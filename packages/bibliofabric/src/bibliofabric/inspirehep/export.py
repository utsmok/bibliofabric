"""Export adapter that maps INSPIRE-HEP literature onto :class:`ExportRecord`."""

from bibliofabric.export.record import ExportAuthor, ExportRecord, WorkType, as_record

from .models import LiteratureRecord

_DOC_TYPES: dict[str, WorkType] = {
    "article": "article",
    "conference paper": "conference-paper",
    "book chapter": "chapter",
    "book": "book",
    "thesis": "thesis",
    "report": "report",
    "preprint": "preprint",
}


def _doi(value: str | None) -> str | None:
    """Normalize one DOI string to its bare lower-case form."""
    if not value:
        return None
    return value.removeprefix("https://doi.org/").lower()


def _orcid(ids: list) -> str | None:
    """The bare ORCID from an INSPIRE id list, when the author carries one."""
    for identifier in ids:
        if (identifier.id_schema or "").lower() == "orcid" and identifier.value:
            return identifier.value.removeprefix("https://orcid.org/")
    return None


@as_record.register
def _(work: LiteratureRecord) -> ExportRecord:
    """Map one INSPIRE-HEP literature record to an export record."""
    metadata = work.metadata
    if metadata is None:
        return ExportRecord(source="inspirehep", source_id=work.id)
    pub_info = metadata.publication_info[0] if metadata.publication_info else None
    document_type = next(
        (kind for kind in metadata.document_type if kind in _DOC_TYPES),
        "",
    )
    work_type: WorkType = _DOC_TYPES.get(document_type, "article")
    earliest = metadata.earliest_date or metadata.preprint_date
    return ExportRecord(
        title=metadata.titles[0].title if metadata.titles else None,
        type=work_type,
        authors=tuple(
            ExportAuthor(
                name=author.full_name or "",
                family=author.last_name,
                given=author.first_name,
                orcid=_orcid(author.ids),
                affiliations=tuple(
                    affiliation.value
                    for affiliation in author.affiliations
                    if affiliation.value
                ),
            )
            for author in metadata.authors
        ),
        year=pub_info.year
        if pub_info and pub_info.year
        else int(earliest[:4])
        if earliest and earliest[:4].isdigit()
        else None,
        date=earliest,
        venue=pub_info.journal_title if pub_info else None,
        volume=pub_info.journal_volume if pub_info else None,
        issue=pub_info.journal_issue if pub_info else None,
        first_page=pub_info.page_start if pub_info else None,
        last_page=pub_info.page_end if pub_info else None,
        doi=next(
            (_doi(doi.value) for doi in metadata.dois if doi.value),
            None,
        ),
        arxiv_id=next(
            (eprint.value for eprint in metadata.arxiv_eprints if eprint.value),
            None,
        ),
        abstract=metadata.abstracts[0].value if metadata.abstracts else None,
        keywords=tuple(
            dict.fromkeys(
                [keyword.value for keyword in metadata.keywords if keyword.value]
                + [
                    category.term
                    for category in metadata.inspire_categories
                    if category.term
                ]
            )
        ),
        cited_by_count=metadata.citation_count,
        source="inspirehep",
        source_id=str(metadata.control_number or work.id or "") or None,
    )
