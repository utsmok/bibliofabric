"""Models for Open Library author records."""

from pydantic import BaseModel, ConfigDict

from bibliofabric import SafeList, SafeStr

from .common import Link, SafeText, Timestamp, TypeRef


class Author(BaseModel):
    """An Open Library author record (``/authors/{olid}.json``).

    ``remote_ids`` maps id schemes (``wikidata``, ``viaf``, ``isni``,
    ``goodreads``, and more) to their values. ``photos`` lists cover ids
    usable with the covers service.
    """

    key: SafeStr | None = None
    name: SafeStr | None = None
    personal_name: SafeStr | None = None
    type: TypeRef | None = None
    birth_date: SafeStr | None = None
    death_date: SafeStr | None = None
    bio: SafeText | None = None
    alternate_names: SafeList[str] = []
    remote_ids: dict[str, str] = {}
    photos: SafeList[int] = []
    links: SafeList[Link] = []
    top_subjects: SafeList[str] = []
    top_work: SafeStr | None = None
    work_count: int | None = None
    source_records: SafeList[str] = []
    location: SafeList[str] = []
    created: Timestamp | None = None
    last_modified: Timestamp | None = None
    latest_revision: int | None = None
    revision: int | None = None
    # Search-index fields of /search/authors.json.
    date: SafeStr | None = None
    ratings_average: float | None = None
    ratings_count: int | None = None
    ratings_count_1: int | None = None
    ratings_count_2: int | None = None
    ratings_count_3: int | None = None
    ratings_count_4: int | None = None
    ratings_count_5: int | None = None
    ratings_sortable: float | None = None
    already_read_count: int | None = None
    currently_reading_count: int | None = None
    want_to_read_count: int | None = None
    stopped_reading_count: int | None = None
    readinglog_count: int | None = None

    model_config = ConfigDict(extra="allow")


__all__ = ["Author"]
