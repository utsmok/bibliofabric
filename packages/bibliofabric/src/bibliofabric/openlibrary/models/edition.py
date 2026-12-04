"""Models for Open Library edition records."""

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeList, SafeStr

from .common import (
    Contributor,
    KeyList,
    NameRef,
    SafeText,
    Timestamp,
    TypeRef,
)


class WorkRef(BaseModel):
    """The work an edition belongs to."""

    key: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class Edition(BaseModel):
    """An Open Library edition record.

    ``get()`` on ``client.editions`` and ``client.books`` both return this
    model: the ``/books/{olid}.json`` record and the record that
    ``/isbn/{isbn}.json`` redirects to share the shape.
    """

    key: SafeStr | None = None
    title: SafeStr | None = None
    subtitle: SafeStr | None = None
    full_title: SafeStr | None = None
    authors: SafeList[NameRef] = []
    works: SafeList[WorkRef] = []
    type: TypeRef | None = None
    publishers: SafeList[str] = []
    publish_date: SafeStr | None = None
    publish_places: SafeList[str] = []
    publish_country: SafeStr | None = None
    copyright_date: SafeStr | None = None
    isbn_10: SafeList[str] = []
    isbn_13: SafeList[str] = []
    identifiers: dict[str, list[str]] = {}
    classifications: dict[str, list[str]] = {}
    lc_classifications: SafeList[str] = []
    dewey_decimal_class: SafeList[str] = []
    oclc_numbers: SafeList[str] = []
    languages: KeyList = []
    number_of_pages: int | None = None
    pagination: SafeStr | None = None
    physical_format: SafeStr | None = None
    physical_dimensions: SafeStr | None = None
    weight: SafeStr | None = None
    edition_name: SafeStr | None = None
    series: SafeList[str] = []
    translation_of: SafeStr | None = None
    translated_from: SafeList[NameRef] = []
    covers: SafeList[int] = []
    cover_url: dict[str, str] = {}
    first_sentence: SafeText | None = None
    notes: SafeText | None = None
    contributors: SafeList[Contributor] = []
    by_statement: SafeStr | None = None
    source_records: SafeList[str] = []
    work_titles: SafeList[str] = []
    subjects: SafeList[str] = []
    subject_places: SafeList[str] = []
    subject_people: SafeList[str] = []
    subject_times: SafeList[str] = []
    genres: SafeList[str] = []
    created: Timestamp | None = None
    last_modified: Timestamp | None = None
    latest_revision: int | None = None
    revision: int | None = None

    model_config = ConfigDict(extra="allow")


__all__ = ["Edition", "WorkRef"]
