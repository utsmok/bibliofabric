"""Export adapters that map OpenStax books onto :class:`ExportRecord`."""

from bibliofabric.export.record import ExportAuthor, ExportRecord, as_record
from bibliofabric.ids import normalize_isbn

from .models import Book


def _year(book: Book) -> int | None:
    """The publication year behind a ``publish_date`` such as ``2025-03-05``."""
    text = book.publish_date
    return int(text[:4]) if text and text[:4].isdigit() else None


@as_record.register
def _(book: Book) -> ExportRecord:
    """Map one OpenStax book to an export record.

    OpenStax publishes no DOIs for its textbooks, so ``doi`` stays empty.
    The license is the Creative Commons license the CMS names in
    ``license_name`` (``license_version`` rides in ``extra``). ``publisher``
    is OpenStax itself.
    """
    isbns = [
        normalize_isbn(value)
        for value in (
            book.digital_isbn_13,
            book.print_isbn_13,
            book.print_softcover_isbn_13,
            book.assignable_isbn_13,
        )
        if value
    ]
    extra: dict[str, object] = {}
    if book.license_version:
        extra["license_version"] = book.license_version
    if book.book_uuid:
        extra["book_uuid"] = book.book_uuid
    return ExportRecord(
        title=book.title,
        type="book",
        authors=tuple(ExportAuthor(name=name) for name in book.author_names),
        year=_year(book),
        date=book.publish_date,
        publisher="OpenStax",
        doi=None,
        url=book.meta.html_url if book.meta else None,
        isbns=tuple(dict.fromkeys(isbns)),
        abstract=book.description,
        keywords=tuple(
            dict.fromkeys(
                subject.subject_name
                for subject in book.book_subjects
                if subject.subject_name
            )
        ),
        language=book.locale_value,
        license=book.license_name,
        source="openstax",
        source_id=book.slug_value,
        extra=extra,
    )
