"""Export adapter: converts the DataCite ``DataCiteDoi`` model for the writers.

The adapter maps what the DOI record carries and never raises on missing
fields. Only creators become authors; contributors are dropped, because
the export formats cannot tell the roles apart. References keep
``References`` relations that carry a DOI, because those are the works
this DOI cites.
"""

from bibliofabric.export.record import ExportAuthor, ExportRecord, WorkType, as_record

from .models.doi import Creator, DataCiteDoi, Publisher

_TYPES: dict[str, WorkType] = {
    "JournalArticle": "article",
    "DataPaper": "dataset",
    "Book": "book",
    "BookChapter": "chapter",
    "ConferencePaper": "conference-paper",
    "Dataset": "dataset",
    "Preprint": "preprint",
    "Report": "report",
    "Dissertation": "thesis",
    "Thesis": "thesis",
    "Software": "software",
    "ComputationalNotebook": "software",
}


def _author(creator: Creator) -> ExportAuthor:
    name = creator.name
    if creator.familyName:
        name = f"{creator.givenName or ''} {creator.familyName}".strip()
    orcid = None
    for identifier in creator.nameIdentifiers:
        scheme = (identifier.nameIdentifierScheme or "").lower()
        value = identifier.nameIdentifier
        if scheme == "orcid" and value:
            orcid = _orcid(value)
            break
    return ExportAuthor(
        name=name or "Unknown",
        family=creator.familyName,
        given=creator.givenName,
        orcid=orcid,
        affiliations=tuple(
            affiliation.name for affiliation in creator.affiliation if affiliation.name
        ),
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
def _(record: DataCiteDoi) -> ExportRecord:
    """Map a DataCite DOI record to an :class:`ExportRecord`."""
    container = record.container
    date = next(
        (entry.date for entry in record.dates if (entry.dateType or "") == "Issued"),
        None,
    )
    abstract = next(
        (
            entry.description
            for entry in record.descriptions
            if (entry.descriptionType or "") == "Abstract"
        ),
        None,
    )
    license_text = next(
        (
            rights.rightsIdentifier or rights.rights
            for rights in record.rightsList
            if rights.rightsIdentifier or rights.rights
        ),
        None,
    )
    publisher = None
    if isinstance(record.publisher, Publisher):
        publisher = record.publisher.name
    elif isinstance(record.publisher, str):
        publisher = record.publisher
    issns: tuple[str, ...] = ()
    if container and container.identifierType == "ISSN" and container.identifier:
        issns = (container.identifier,)
    isbns = tuple(
        entry.identifier
        for entry in (*record.alternateIdentifiers, *record.identifiers)
        if entry.identifier and (entry.identifierType or "") == "ISBN"
    )
    pmid = next(
        (
            entry.identifier
            for entry in (*record.alternateIdentifiers, *record.identifiers)
            if entry.identifier and (entry.identifierType or "") == "PMID"
        ),
        None,
    )
    doi = _doi(record.doi or record.id)
    return ExportRecord(
        title=record.title,
        type=_TYPES.get(record.types.resourceTypeGeneral or "", "other")
        if record.types
        else "other",
        authors=tuple(_author(creator) for creator in record.creators),
        year=record.publicationYear,
        date=date,
        venue=container.title if container else None,
        volume=container.volume if container else None,
        issue=container.issue if container else None,
        first_page=container.firstPage if container else None,
        last_page=container.lastPage if container else None,
        publisher=publisher,
        doi=doi,
        url=record.url,
        issns=issns,
        isbns=isbns,
        pmid=pmid,
        abstract=abstract,
        keywords=tuple(
            subject.subject for subject in record.subjects if subject.subject
        ),
        language=record.language,
        license=license_text,
        references=tuple(
            bare
            for bare in (
                _doi(entry.relatedIdentifier)
                for entry in record.relatedIdentifiers
                if (entry.relationType or "") == "References"
                and (entry.relatedIdentifierType or "") == "DOI"
            )
            if bare
        ),
        cited_by_count=record.citationCount,
        funders=tuple(
            funding.funderName
            for funding in record.fundingReferences
            if funding.funderName
        ),
        source="datacite",
        source_id=doi,
    )
