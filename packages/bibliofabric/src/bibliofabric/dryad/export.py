"""Export adapters that map Dryad datasets onto :class:`ExportRecord`."""

from bibliofabric.export.record import ExportAuthor, ExportRecord, as_record

from .models import DryadDataset, DryadVersion


def _doi(value: str | None) -> str | None:
    """Normalize one DOI string (``doi:10.5061/...``) to its bare form."""
    if not value:
        return None
    return value.removeprefix("https://doi.org/").removeprefix("doi:").lower()


def _authors(authors: list) -> tuple[ExportAuthor, ...]:
    """Map the Dryad author list with ORCID ids and affiliations."""
    mapped = []
    for author in authors:
        affiliations = [author.affiliation] if author.affiliation else []
        affiliations.extend(
            link.organization for link in author.affiliations if link.organization
        )
        mapped.append(
            ExportAuthor(
                name=" ".join(
                    part for part in (author.first_name, author.last_name) if part
                ),
                family=author.last_name,
                given=author.first_name,
                orcid=author.orcid,
                affiliations=tuple(affiliations),
            )
        )
    return tuple(mapped)


def _fields(work: DryadDataset | DryadVersion) -> dict:
    """The fields both datasets and versions carry."""
    return dict(
        title=work.title,
        type="dataset",
        authors=_authors(work.authors),
        year=int(work.publication_date[:4])
        if work.publication_date and work.publication_date[:4].isdigit()
        else None,
        date=work.publication_date,
        abstract=work.abstract,
        keywords=tuple(work.keywords),
        references=tuple(
            related.identifier for related in work.related_works if related.identifier
        ),
    )


@as_record.register
def _(work: DryadDataset) -> ExportRecord:
    """Map one Dryad dataset to an export record."""
    return ExportRecord(
        **_fields(work),
        doi=_doi(work.identifier),
        issns=tuple(
            (work.related_publication_issn,) if work.related_publication_issn else ()
        ),
        license=work.license,
        funders=tuple(
            funder.organization for funder in work.funders if funder.organization
        ),
        source="dryad",
        source_id=_doi(work.identifier) or (str(work.id) if work.id else None),
    )


@as_record.register
def _(work: DryadVersion) -> ExportRecord:
    """Map one Dryad dataset version to an export record."""
    return ExportRecord(
        **_fields(work),
        source="dryad",
        source_id=str(work.id) if work.id is not None else None,
    )
