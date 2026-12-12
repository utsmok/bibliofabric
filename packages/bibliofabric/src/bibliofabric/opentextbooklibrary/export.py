"""Export adapter: turn Open Textbook Library textbooks into source-neutral records.

Importing this module registers the adapter on
:func:`bibliofabric.export.as_record`.
"""

from bibliofabric.export import ExportAuthor, ExportRecord, as_record

from .models import Textbook

#: The export formats carry no way to tell authors and editors apart while
#: keeping both, so the adapter maps only credited authors.
_AUTHOR_ROLES = ("Author",)


@as_record.register
def _(textbook: Textbook) -> ExportRecord:
    """Convert a :class:`~bibliofabric.opentextbooklibrary.models.Textbook`
    to an :class:`~bibliofabric.export.ExportRecord`.

    The library records no DOI, so ``doi`` stays ``None`` and ``url`` is
    the Open Textbook Library landing page. Subject names map to
    ``keywords``; authors are the contributors credited as ``Author``;
    editors, reviews, and per-format links stay out of the typed fields and
    travel in ``extra``.
    """
    authors = tuple(
        ExportAuthor(
            name=" ".join(
                part
                for part in (
                    contributor.first_name,
                    contributor.middle_name,
                    contributor.last_name,
                )
                if part
            )
            or "Unknown",
            given=contributor.first_name,
            family=contributor.last_name,
        )
        for contributor in textbook.contributors
        if contributor.contribution in _AUTHOR_ROLES
    )
    formats = [
        {"type": book_format.type, "url": book_format.url}
        for book_format in textbook.formats
        if book_format.type or book_format.url
    ]
    return ExportRecord(
        title=textbook.title,
        type="book",
        authors=authors,
        year=textbook.copyright_year,
        date=str(textbook.copyright_year) if textbook.copyright_year else None,
        publisher=(textbook.publishers[0].name if textbook.publishers else None),
        url=textbook.url,
        isbns=tuple(isbn for isbn in (textbook.isbn10, textbook.isbn13) if isbn),
        abstract=textbook.description,
        keywords=tuple(subject.name for subject in textbook.subjects if subject.name),
        language=textbook.language,
        license=textbook.license,
        source="opentextbooklibrary",
        source_id=str(textbook.id) if textbook.id is not None else None,
        extra={
            "rating": textbook.rating,
            "reviews_count": textbook.textbook_reviews_count,
            "formats": formats,
        },
    )
