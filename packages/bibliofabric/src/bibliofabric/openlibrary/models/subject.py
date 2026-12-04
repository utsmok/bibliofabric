"""Models for the Open Library subject routes."""

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeList, SafeStr


class SubjectAuthor(BaseModel):
    """An author reference in a subject work entry."""

    key: SafeStr | None = None
    name: SafeStr | None = None

    model_config = ConfigDict(extra="allow")


class SubjectWork(BaseModel):
    """One work in the works list of a subject.

    ``authors`` carries each contributing author's key and name, which the
    work record itself omits.
    """

    key: SafeStr | None = None
    title: SafeStr | None = None
    authors: SafeList[SubjectAuthor] = []
    edition_count: int | None = None
    cover_id: int | None = None
    cover_edition_key: SafeStr | None = None
    first_publish_year: int | None = None
    subject: SafeList[str] = []
    person: SafeList[str] = []
    place: SafeList[str] = []
    time: SafeList[str] = []
    ia: SafeList[str] = []
    ia_collection: SafeList[str] = []
    lending_edition: SafeStr | None = None
    lending_identifier: SafeStr | None = None
    ebook_access: SafeStr | None = None
    public_scan: bool | None = None
    has_fulltext: bool | None = None

    model_config = ConfigDict(extra="allow")


class Subject(BaseModel):
    """The works under one subject (``/subjects/{name}.json``).

    The route answers 200 with an empty ``works`` list for a name Open
    Library does not know, and ``work_count`` is the number of works under
    the subject, not the number served on the page.
    """

    key: SafeStr | None = None
    name: SafeStr | None = None
    subject_type: SafeStr | None = None
    type: SafeStr | None = None
    work_count: int | None = None
    works: SafeList[SubjectWork] = []

    model_config = ConfigDict(extra="allow")


__all__ = ["Subject", "SubjectAuthor", "SubjectWork"]
