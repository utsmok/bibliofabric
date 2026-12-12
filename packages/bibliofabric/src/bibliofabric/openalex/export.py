"""Export adapter: converts the OpenAlex ``Work`` model for the writers.

The adapter maps what the Work model carries and never raises on missing
fields. ``references`` keeps the OpenAlex identifiers (bare ``W`` ids),
because the API gives no DOIs for the cited works. PMID and arXiv ids
come from ``ids``; the publisher from the primary location's host
organization; the abstract is rebuilt from the inverted index.
"""

from bibliofabric.export.record import ExportAuthor, ExportRecord, WorkType, as_record
from bibliofabric.export.venue import ExportVenue, as_venue

from .models.source import Source
from .models.work import Authorship, Work

_TYPES: dict[str, WorkType] = {
    "journal-article": "article",
    "article": "article",
    "book": "book",
    "book-chapter": "chapter",
    "proceedings-article": "conference-paper",
    "dataset": "dataset",
    "preprint": "preprint",
    "report": "report",
    "dissertation": "thesis",
}

_BARE_ID_WRAPPERS = (
    "https://openalex.org/",
    "https://pubmed.ncbi.nlm.nih.gov/",
)


def _bare_id(value: str | None) -> str | None:
    """Strip the resolver URL that OpenAlex prefixes to entity ids."""
    if value is None:
        return None
    for prefix in _BARE_ID_WRAPPERS:
        if value.startswith(prefix):
            return value[len(prefix) :] or None
    return value or None


def _bare_ids(values: list[str]) -> tuple[str, ...]:
    """Bare entity ids for a list of OpenAlex id URLs."""
    return tuple(bare for bare in (_bare_id(value) for value in values) if bare)


def _author(authorship: Authorship) -> ExportAuthor:
    author = authorship.author
    orcid = _orcid(author.orcid) if author else None
    return ExportAuthor(
        name=authorship.raw_author_name
        or (author.display_name if author else "")
        or "Unknown",
        orcid=orcid,
        affiliations=tuple(authorship.raw_affiliation_strings),
    )


def _doi(value: str | None) -> str | None:
    """Normalize one DOI string to its bare lower-case form."""
    if not value:
        return None
    value = (
        value.removeprefix("https://doi.org/")
        .removeprefix("http://doi.org/")
        .removeprefix("doi:")
    )
    return value.strip().lower() or None


def _orcid(value: str | None) -> str | None:
    """Normalize one ORCID to its bare form."""
    if not value:
        return None
    return (
        value.removeprefix("https://orcid.org/")
        .removeprefix("http://orcid.org/")
        .strip()
        or None
    )


@as_record.register
def _(work: Work) -> ExportRecord:
    """Map an OpenAlex work to an :class:`ExportRecord`."""
    location = work.primary_location
    source = location.source if location else None
    ids = work.ids
    biblio = work.biblio
    url = location.landing_page_url if location else None
    return ExportRecord(
        title=work.title or work.display_name,
        type=_TYPES.get(work.type or "", "other"),
        authors=tuple(_author(authorship) for authorship in work.authorships),
        year=work.publication_year,
        date=work.publication_date,
        venue=source.display_name if source else None,
        volume=biblio.volume if biblio else None,
        issue=biblio.issue if biblio else None,
        first_page=biblio.first_page if biblio else None,
        last_page=biblio.last_page if biblio else None,
        publisher=source.host_organization_name if source else None,
        doi=_doi(work.doi),
        url=url,
        issns=tuple(source.issn) if source else (),
        pmid=_bare_id(ids.pmid) if ids else None,
        arxiv_id=_bare_id(ids.arxiv) if ids else None,
        abstract=work.reconstructed_abstract,
        keywords=tuple(
            keyword.display_name for keyword in work.keywords if keyword.display_name
        ),
        language=work.language,
        license=location.license if location else None,
        references=_bare_ids(work.referenced_works),
        cited_by_count=work.cited_by_count,
        funders=tuple(
            funder.display_name for funder in work.funders if funder.display_name
        ),
        source="openalex",
        source_id=_bare_id(work.id),
    )


@as_venue.register
def _(source: Source) -> ExportVenue:
    """Map an OpenAlex source to an :class:`ExportVenue`."""
    return ExportVenue(
        title=source.display_name or "Unknown",
        issn_l=source.issn_l,
        issns=tuple(source.issn),
        publisher=source.host_organization_name,
        url=source.homepage_url,
    )
