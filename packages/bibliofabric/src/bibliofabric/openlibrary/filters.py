"""Pydantic filter models for the Open Library search routes.

Every field maps to one query parameter of the route; the API ignores
unknown parameters, and extra fields stay usable through ``extra="allow"``.
A sequence value repeats its parameter once per value.
"""

from collections.abc import Sequence

from pydantic import BaseModel, ConfigDict

_StrFilter = str | Sequence[str] | None
_SharedConfig = ConfigDict(extra="allow", populate_by_name=True)


class WorkFilters(BaseModel):
    """Filter model for the ``/search.json`` works route.

    ``author`` matches author names, not ids; ``author_key`` matches the
    ``OL…A`` id. ``publish_year`` accepts one year, a comma-separated list
    of years, or a Solr range like ``[2000 TO 2005]``. ``language`` takes
    MARC language codes (``eng``). ``has_fulltext`` narrows to scanned
    books with searchable text.
    """

    model_config = _SharedConfig

    title: _StrFilter = None
    author: _StrFilter = None
    author_key: _StrFilter = None
    subject: _StrFilter = None
    place: _StrFilter = None
    person: _StrFilter = None
    time: _StrFilter = None
    publisher: _StrFilter = None
    language: _StrFilter = None
    publish_year: _StrFilter = None
    isbn: _StrFilter = None
    ia: _StrFilter = None
    has_fulltext: bool | None = None
    public_scan: bool | None = None


class AuthorFilters(BaseModel):
    """Filter model for the ``/search/authors.json`` route.

    The route documents ``q`` as its only parameter; other Solr author
    fields travel through ``params=`` or extra fields.
    """

    model_config = _SharedConfig

    q: _StrFilter = None


class SubjectFilters(BaseModel):
    """Filter model for the ``/search/subjects.json`` route.

    The route documents ``q``; extra Solr subject fields travel through
    ``params=`` or extra fields.
    """

    model_config = _SharedConfig

    q: _StrFilter = None


__all__ = ["AuthorFilters", "SubjectFilters", "WorkFilters"]
