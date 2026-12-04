"""Models for Open Library work records."""

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeList, SafeStr

from .common import Excerpt, KeyList, Link, NameRef, SafeText, Timestamp, TypeRef


class AuthorRole(BaseModel):
    """One author contribution of a work.

    ``author`` carries the ``/authors/…`` key of the author record and
    ``type`` the role (``/type/author_role``).
    """

    author: NameRef | None = None
    type: TypeRef | None = None

    model_config = ConfigDict(extra="allow")


class Work(BaseModel):
    """An Open Library work record.

    ``client.works.get()`` returns the ``/works/{olid}.json`` record and
    ``client.works.search()`` returns the search documents of
    ``/search.json``; both validate into this model, and the search index
    serves its own field vocabulary (``author_key``, ``edition_count``,
    ``first_publish_year``, and so on). ``covers`` lists cover ids usable
    with the covers service; ``-1`` entries are deleted covers.
    """

    key: SafeStr | None = None
    title: SafeStr | None = None
    subtitle: SafeStr | None = None
    authors: SafeList[AuthorRole] = []
    type: TypeRef | None = None
    description: SafeText | None = None
    covers: SafeList[int] = []
    subjects: SafeList[str] = []
    subject_people: SafeList[str] = []
    subject_places: SafeList[str] = []
    subject_times: SafeList[str] = []
    excerpts: SafeList[Excerpt] = []
    links: SafeList[Link] = []
    first_publish_date: SafeStr | None = None
    ddc_classifications: SafeList[str] = []
    lc_classifications: SafeList[str] = []
    genres: KeyList = []
    literary_forms: KeyList = []
    location: SafeStr | None = None
    created: Timestamp | None = None
    last_modified: Timestamp | None = None
    latest_revision: int | None = None
    revision: int | None = None
    # Search-index fields of /search.json (search documents carry these
    # instead of the record fields above; both validate into this model).
    author_key: SafeList[str] = []
    author_name: SafeList[str] = []
    first_publish_year: int | None = None
    edition_count: int | None = None
    edition_key: SafeList[str] = []
    cover_edition_key: SafeStr | None = None
    cover_i: int | None = None
    cover_height: int | None = None
    cover_width: int | None = None
    language: SafeList[str] = []
    publisher: SafeList[str] = []
    publish_date: SafeList[str] = []
    publish_year: SafeList[int] = []
    subject: SafeList[str] = []
    person: SafeList[str] = []
    place: SafeList[str] = []
    time: SafeList[str] = []
    has_fulltext: bool | None = None
    public_scan_b: bool | None = None
    ebook_access: SafeStr | None = None
    ia: SafeList[str] = []
    ia_collection: SafeList[str] = []
    ia_box_id: SafeList[str] = []
    lending_edition_s: SafeStr | None = None
    lending_identifier_s: SafeStr | None = None
    printdisabled_s: SafeStr | None = None
    id_goodreads: SafeList[str] = []
    id_librarything: SafeList[str] = []
    id_amazon: SafeList[str] = []
    last_modified_i: int | None = None
    first_published_i: int | None = None

    model_config = ConfigDict(extra="allow")


__all__ = ["AuthorRole", "Work"]
