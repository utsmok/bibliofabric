"""Models for OpenStax books, their subjects, authors, and resources."""

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeList, SafeStr

_Shared = ConfigDict(extra="allow", populate_by_name=True)


class PageMeta(BaseModel):
    """The ``meta`` object that every Wagtail page answer carries.

    ``html_url`` is the public page on ``openstax.org`` and ``detail_url``
    the CMS API route of the same record.
    """

    slug: SafeStr | None = None
    type: SafeStr | None = None
    detail_url: SafeStr | None = None
    html_url: SafeStr | None = None
    seo_title: SafeStr | None = None
    search_description: SafeStr | None = None
    first_published_at: SafeStr | None = None
    locale: SafeStr | None = None
    html: SafeStr | None = None

    model_config = _Shared


class BookAuthor(BaseModel):
    """One named author of a book.

    OpenStax keeps the name as one string; ``university`` is the
    affiliation as the CMS stores it. ``senior_author`` and
    ``display_at_top`` are display flags of the book page.
    """

    name: SafeStr | None = None
    university: SafeStr | None = None
    country: SafeStr | None = None
    senior_author: bool | None = None
    display_at_top: bool | None = None

    model_config = _Shared


class AuthorBlock(BaseModel):
    """The ``authors`` StreamField block of a book record."""

    type: SafeStr | None = None
    value: BookAuthor | None = None
    id: SafeStr | None = None

    model_config = _Shared


class BookSubject(BaseModel):
    """One subject page a book belongs to, embedded in the book record."""

    id: int | None = None
    subject_name: SafeStr | None = None
    subject_page_content: SafeStr | None = None
    subject_search_description: SafeStr | None = None

    model_config = _Shared


class K12BookSubject(BaseModel):
    """One K-12 subject label of a book, embedded in the book record."""

    id: int | None = None
    subject_name: SafeStr | None = None
    subject_category: SafeStr | None = None

    model_config = _Shared


class BookCategory(BaseModel):
    """One subject and category pair of a book, embedded in the book record."""

    id: int | None = None
    subject_name: SafeStr | None = None
    subject_category: SafeStr | None = None

    model_config = _Shared


class Translation(BaseModel):
    """One translated edition of a book, as locale and slug."""

    locale: SafeStr | None = None
    slug: SafeStr | None = None

    model_config = _Shared


class TranslationBlock(BaseModel):
    """The ``translations`` StreamField block of a book record."""

    type: SafeStr | None = None
    value: SafeList[Translation] = []
    id: SafeStr | None = None

    model_config = _Shared


class BookResource(BaseModel):
    """One instructor or student resource of a book.

    ``link_external``, ``link_page``, and ``link_document_url`` carry the
    three link kinds the CMS allows; exactly one is normally set.
    """

    resource_heading: SafeStr | None = None
    resource_description: SafeStr | None = None
    resource_unlocked: bool | None = None
    link_external: SafeStr | None = None
    link_document_url: SafeStr | None = None
    link_document_title: SafeStr | None = None
    link_text: SafeStr | None = None
    resource_category: SafeStr | None = None
    featured: bool | None = None
    hidden: bool | None = None

    model_config = _Shared


class Video(BaseModel):
    """One video entry inside a book's ``videos`` block."""

    title: SafeStr | None = None
    description: SafeStr | None = None

    model_config = _Shared


class VideoBlock(BaseModel):
    """The ``videos`` StreamField block of a book record."""

    type: SafeStr | None = None
    value: SafeList[Video] = []
    id: SafeStr | None = None

    model_config = _Shared


class Book(BaseModel):
    """One book page of the OpenStax catalog.

    ``client.books.search()`` and ``client.books.get()`` both return this
    model. The CMS answers every field it knows unless the request selects
    fields, so fields the caller did not select stay ``None``. The
    description fields carry HTML. ISBN fields are strings as the CMS
    stores them, one ISBN-13 each.
    """

    id: int | None = None
    meta: PageMeta | None = None
    title: SafeStr | None = None
    slug: SafeStr | None = None
    created: SafeStr | None = None
    updated: SafeStr | None = None
    locale: SafeStr | None = None
    book_state: SafeStr | None = None
    cnx_id: SafeStr | None = None
    book_uuid: SafeStr | None = None
    publish_date: SafeStr | None = None
    description: SafeStr | None = None
    cover_url: SafeStr | None = None
    title_image_url: SafeStr | None = None
    webview_link: SafeStr | None = None
    webview_rex_link: SafeStr | None = None
    pdf_url: SafeStr | None = None
    high_resolution_pdf_url: SafeStr | None = None
    digital_isbn_13: SafeStr | None = None
    print_isbn_13: SafeStr | None = None
    print_softcover_isbn_13: SafeStr | None = None
    assignable_isbn_13: SafeStr | None = None
    bookshare_link: SafeStr | None = None
    amazon_link: SafeStr | None = None
    license_name: SafeStr | None = None
    license_version: SafeStr | None = None
    license_url: SafeStr | None = None
    license_text: SafeStr | None = None
    is_ap: bool | None = None
    errata_content: SafeStr | None = None
    last_updated_pdf: SafeStr | None = None
    adoptions: int | None = None
    savings: int | None = None
    authors: SafeList[AuthorBlock] = []
    book_subjects: SafeList[BookSubject] = []
    k12book_subjects: SafeList[K12BookSubject] = []
    book_categories: SafeList[BookCategory] = []
    book_faculty_resources: SafeList[BookResource] = []
    book_student_resources: SafeList[BookResource] = []
    translations: SafeList[TranslationBlock] = []
    videos: SafeList[VideoBlock] = []

    model_config = _Shared

    @property
    def slug_value(self) -> str | None:
        """The page slug, from the direct field or the ``meta`` object."""
        return self.slug or (self.meta.slug if self.meta else None)

    @property
    def locale_value(self) -> str | None:
        """The page locale, from the direct field or the ``meta`` object."""
        return self.locale or (self.meta.locale if self.meta else None)

    @property
    def author_names(self) -> tuple[str, ...]:
        """The author names of this book, in display order."""
        return tuple(
            block.value.name
            for block in self.authors
            if block.value and block.value.name
        )


__all__ = [
    "AuthorBlock",
    "Book",
    "BookAuthor",
    "BookCategory",
    "BookResource",
    "BookSubject",
    "K12BookSubject",
    "PageMeta",
    "Translation",
    "TranslationBlock",
    "Video",
    "VideoBlock",
]
