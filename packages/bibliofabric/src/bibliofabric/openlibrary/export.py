"""Export adapters that map Open Library works and editions onto :class:`ExportRecord`."""

from bibliofabric.export.record import ExportAuthor, ExportRecord, as_record

from .models import Edition, Work


def _source_id(key: str | None) -> str | None:
    """The OLID behind a key such as ``/works/OL45804W``."""
    return key.rsplit("/", 1)[-1] if key else None


@as_record.register
def _(work: Work) -> ExportRecord:
    """Map one Open Library work (record or search document) to an export record."""
    if work.author_name:
        authors = tuple(
            ExportAuthor(
                name=name,
                orcid=None,
            )
            for name in work.author_name
        )
    else:
        authors = tuple(
            ExportAuthor(name=_source_id(role.author.key) or "")
            for role in work.authors
            if role.author and role.author.key
        )
    year = work.first_publish_year or (
        int(work.first_publish_date[:4])
        if work.first_publish_date and work.first_publish_date[:4].isdigit()
        else None
    )
    return ExportRecord(
        title=work.title,
        type="book",
        authors=authors,
        year=year,
        date=work.first_publish_date,
        publisher=work.publisher[0] if work.publisher else None,
        issns=(),
        isbns=(),
        abstract=work.description,
        keywords=tuple(dict.fromkeys(work.subjects + work.subject_people)),
        language=work.language[0] if work.language else None,
        source="openlibrary",
        source_id=_source_id(work.key),
    )


@as_record.register
def _(work: Edition) -> ExportRecord:
    """Map one Open Library edition to an export record."""
    year_text = work.publish_date
    isbns = tuple(dict.fromkeys(work.isbn_13 + work.isbn_10))
    languages = tuple(key.rsplit("/", 1)[-1] for key in work.languages if key)
    return ExportRecord(
        title=work.title,
        type="book",
        year=int(year_text[:4]) if year_text and year_text[:4].isdigit() else None,
        date=year_text,
        publisher=work.publishers[0] if work.publishers else None,
        doi=None,
        isbns=isbns,
        language=languages[0] if languages else None,
        source="openlibrary",
        source_id=_source_id(work.key),
    )
