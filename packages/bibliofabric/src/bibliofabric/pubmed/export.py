"""Export adapters that map PubMed records onto :class:`ExportRecord`."""

from bibliofabric.export.record import ExportAuthor, ExportRecord, WorkType, as_record

from .models import PubmedArticle, Summary

_PUB_TYPES: dict[str, WorkType] = {
    "Journal Article": "article",
    "Review": "article",
    "Meta-Analysis": "article",
    "Clinical Trial": "article",
    "Comparative Study": "article",
    "Randomized Controlled Trial": "article",
    "Preprint": "preprint",
    "Book": "book",
    "Book Chapter": "chapter",
    "Conference Paper": "conference-paper",
    "Technical Report": "report",
    "Thesis": "thesis",
}


def _doi(value: str | None) -> str | None:
    """Normalize one DOI string to its bare lower-case form."""
    if not value:
        return None
    return value.removeprefix("https://doi.org/").lower()


def _pages(value: str | None) -> tuple[str | None, str | None]:
    """Split a page range such as ``1-10`` into its first and last page."""
    if not value or "-" not in value:
        return None, None
    first, last = value.split("-", 1)
    return first.strip(), last.strip()


def _work_type(work: PubmedArticle) -> WorkType:
    """Map the publication type list to a work type."""
    citation = work.medline_citation
    article = citation.article if citation else None
    if article and article.publication_types:
        for kind in article.publication_types:
            if kind in _PUB_TYPES:
                return _PUB_TYPES[kind]
    return "article"


def _year(article_date_year: str | None, fallback: str | None) -> int | None:
    """Parse a four digit year string from either date source."""
    for value in (article_date_year, fallback):
        if value and value.isdigit():
            return int(value)
    return None


@as_record.register
def _(work: PubmedArticle) -> ExportRecord:
    """Map one full PubMed article record to an export record."""
    citation = work.medline_citation
    article = citation.article if citation else None
    journal = article.journal if article else None
    issue = journal.journal_issue if journal else None
    pub_date = issue.pub_date if issue else None
    abstract = None
    if article and article.abstract_sections:
        abstract = " ".join(
            section.text for section in article.abstract_sections if section.text
        )
    ids = (
        {ref.id_type: ref.value for ref in (work.pubmed_data.article_ids or [])}
        if work.pubmed_data
        else {}
    )
    doi = _doi(ids.get("doi"))
    if (
        not doi
        and article
        and article.elocation_id
        and article.elocation_id.eid_type == "doi"
    ):
        doi = _doi(article.elocation_id.value)
    first_page, last_page = _pages(
        article.pagination[0] if article and article.pagination else None
    )
    authors = []
    for author in (article.authors or []) if article else []:
        orcid = next(
            (
                identifier.value
                for identifier in (author.identifiers or [])
                if identifier.source == "ORCID" and identifier.value
            ),
            None,
        )
        authors.append(
            ExportAuthor(
                name=author.collective_name
                or " ".join(
                    part for part in (author.fore_name, author.last_name) if part
                ),
                family=author.last_name,
                given=author.fore_name,
                orcid=orcid,
                affiliations=tuple(author.affiliations or ()),
            )
        )
    references = []
    for reference in (work.pubmed_data.references or []) if work.pubmed_data else []:
        ref_ids = {ref.id_type: ref.value for ref in (reference.article_ids or [])}
        references.append(
            _doi(ref_ids.get("doi")) or ref_ids.get("pmid") or reference.citation or ""
        )
    funders = tuple(
        dict.fromkeys(
            grant.agency
            for grant in ((citation.grants or []) if citation else [])
            if grant and grant.agency
        )
    )
    return ExportRecord(
        title=article.title if article else None,
        type=_work_type(work),
        authors=tuple(authors),
        year=_year(
            pub_date.year if pub_date else None,
            citation.date_completed.year
            if citation and citation.date_completed
            else None,
        ),
        date=None
        if not pub_date
        else "-".join(
            part for part in (pub_date.year, pub_date.month, pub_date.day) if part
        ),
        venue=journal.title if journal else None,
        venue_abbreviation=journal.iso_abbreviation if journal else None,
        volume=issue.volume if issue else None,
        issue=issue.issue if issue else None,
        first_page=first_page,
        last_page=last_page,
        publisher=None,
        doi=doi,
        issns=tuple((journal.issn,) if journal and journal.issn else ()),
        pmid=citation.pmid if citation else ids.get("pmid"),
        abstract=abstract,
        keywords=tuple(citation.keywords or ()) if citation else (),
        language=article.languages[0] if article and article.languages else None,
        references=tuple(ref for ref in references if ref),
        funders=funders,
        source="pubmed",
        source_id=citation.pmid if citation else ids.get("pmid"),
    )


@as_record.register
def _(work: Summary) -> ExportRecord:
    """Map one PubMed esummary hit to an export record."""
    ids = {ref.idtype: ref.value for ref in (work.articleids or []) if ref.idtype}
    first_page, last_page = _pages(work.pages)
    kind = next((name for name in (work.pubtype or []) if name in _PUB_TYPES), "")
    work_type: WorkType = _PUB_TYPES.get(kind, "article" if work.source else "other")
    return ExportRecord(
        title=work.title,
        type=work_type,
        authors=tuple(
            ExportAuthor(name=author.name or "")
            for author in (work.authors or [])
            if author.name
        ),
        year=int(work.pubdate[:4])
        if work.pubdate and work.pubdate[:4].isdigit()
        else None,
        date=work.pubdate,
        venue=work.source,
        volume=work.volume,
        issue=work.issue,
        first_page=first_page,
        last_page=last_page,
        doi=_doi(ids.get("doi")),
        issns=tuple(issn for issn in (work.issn, work.essn) if issn),
        pmid=work.uid or ids.get("pmid"),
        language=work.lang[0] if work.lang else None,
        source="pubmed",
        source_id=work.uid or ids.get("pmid"),
    )
