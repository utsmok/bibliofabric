"""Export adapters that map Europe PMC articles onto :class:`ExportRecord`."""

from bibliofabric.export.record import ExportAuthor, ExportRecord, WorkType, as_record

from .models.article import Citation
from .models.search import Article

_PUB_TYPES: dict[str, WorkType] = {
    "Journal article": "article",
    "Journal Article": "article",
    "research-article": "article",
    "Editorial Article": "article",
    "Review": "article",
    "Newspaper article": "article",
    "Editorial": "article",
    "Letter": "article",
    "Preprint": "preprint",
    "Book": "book",
    "Book chapter": "chapter",
    "Conference paper": "conference-paper",
    "Thesis": "thesis",
    "Dataset": "dataset",
}


def _doi(value: str | None) -> str | None:
    """Normalize one DOI string to its bare lower-case form."""
    if not value:
        return None
    return value.removeprefix("https://doi.org/").lower()


def _work_type(work: Article) -> WorkType:
    """Map the publication type list to a work type."""
    if work.pub_type_list:
        for kind in work.pub_type_list:
            if kind in _PUB_TYPES:
                return _PUB_TYPES[kind]
    return "article" if work.journal_title else "other"


def _pages(value: str | None) -> tuple[str | None, str | None]:
    """Split a page range such as ``1-10`` into its first and last page."""
    if not value or "-" not in value:
        return None, None
    first, last = value.split("-", 1)
    return first.strip(), last.strip()


def _authors(work: Article) -> tuple[ExportAuthor, ...]:
    """Map the author list, with ORCID ids and affiliations when present."""
    authors: list[ExportAuthor] = []
    for author in (work.author_list.author or []) if work.author_list else []:
        orcid = (
            author.author_id.value
            if author.author_id and (author.author_id.type or "").lower() == "orcid"
            else None
        )
        affiliations = (
            author.author_affiliation_details_list.author_affiliation
            if author.author_affiliation_details_list
            else []
        ) or []
        authors.append(
            ExportAuthor(
                name=author.full_name or author.collective_name or "",
                family=author.last_name,
                given=author.first_name,
                orcid=orcid,
                affiliations=tuple(
                    link.affiliation
                    for link in affiliations
                    if link and link.affiliation
                ),
            )
        )
    return tuple(authors)


@as_record.register
def _(work: Article) -> ExportRecord:
    """Map one Europe PMC search or core article to an export record."""
    info = work.journal_info
    journal = info.journal if info else None
    first_page, last_page = _pages(work.page_info)
    pub_year = work.pub_year
    year = (
        info.year_of_publication
        if info and info.year_of_publication
        else int(pub_year)
        if pub_year and pub_year.isdigit()
        else None
    )
    date = work.first_publication_date or (info.date_of_publication if info else None)
    issns = tuple(
        issn
        for issn in (
            work.journal_issn,
            journal.issn if journal else None,
            journal.essn if journal else None,
        )
        if issn
    )
    funders = tuple(
        dict.fromkeys(
            grant.agency
            for grant in ((work.grants_list.grant or []) if work.grants_list else [])
            if grant and grant.agency
        )
    )
    return ExportRecord(
        title=work.title,
        type=_work_type(work),
        authors=_authors(work),
        year=year,
        date=date,
        venue=work.journal_title or (journal.title if journal else None),
        venue_abbreviation=journal.medline_abbreviation if journal else None,
        volume=info.volume if info else work.journal_volume,
        issue=info.issue if info else work.journal_issue,
        first_page=first_page,
        last_page=last_page,
        doi=_doi(work.doi),
        issns=issns,
        pmid=work.pmid,
        abstract=work.abstract_text,
        keywords=tuple((work.keyword_list.keyword or []) if work.keyword_list else ()),
        language=work.language,
        license=work.license,
        cited_by_count=work.cited_by_count,
        funders=funders,
        source="europepmc",
        source_id=work.id,
    )


@as_record.register
def _(work: Citation) -> ExportRecord:
    """Map one Europe PMC citation (a cited or citing work) to an export record."""
    first_page, last_page = _pages(work.page_info)
    return ExportRecord(
        title=work.title,
        type=_PUB_TYPES.get(work.citation_type or "", "article")
        if work.citation_type
        else "article",
        authors=tuple(
            ExportAuthor(name=name.strip())
            for name in work.author_string.split(", ")
            if name.strip()
        )
        if work.author_string
        else (),
        year=work.pub_year,
        venue_abbreviation=work.journal_abbreviation,
        volume=work.volume,
        issue=work.issue,
        first_page=first_page,
        last_page=last_page,
        doi=_doi(work.doi),
        issns=tuple(issn for issn in (work.issn, work.essn) if issn),
        pmid=work.pmid,
        abstract=work.abstract_text,
        cited_by_count=work.cited_by_count,
        source="europepmc",
        source_id=work.id,
    )
