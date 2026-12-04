"""Resource clients for the Open Library read API.

Async modules are the single source of truth;
``scripts/unasync.py`` generates the ``_sync/`` twins.
"""

from collections.abc import Mapping
from typing import Any, override

from pydantic import BaseModel

from bibliofabric import OnError, Resource, unsupported_operation
from bibliofabric.exceptions import ValidationError
from bibliofabric.ids import normalize_isbn
from bibliofabric.paging import Page

from ..dialect import OPENLIBRARY_ENTRIES_DIALECT, OPENLIBRARY_SEARCH_DIALECT
from ..ids import normalize_olid, normalize_subject_slug
from ..models import Author, Edition, Subject, Work


class OpenLibraryResource[E: BaseModel](Resource[E]):
    """Base client for Open Library resources.

    Single-record routes read ``{path}/{id}.json``, and every id accepts
    the bare OLID (``OL45804W``), the record path (``/works/OL45804W``),
    and the full URL.
    """

    @override
    def _item_path(self, id: str | int) -> str:
        return f"{self.path}/{self._normalize_id(str(id))}.json"

    @override
    def _normalize_id(self, value: str) -> str:
        return normalize_olid(value)


class _EntriesListResource[E: BaseModel](Resource[E]):
    """One page of an ``entries`` list route (``.../editions.json``,
    ``.../works.json``): paging by ``page`` and ``limit``, the total in
    ``size``."""

    dialect = OPENLIBRARY_ENTRIES_DIALECT

    @override
    def _search_path(self, query: str | None) -> str:
        del query
        return f"{self.path}.json"


class _EditionsListResource(_EntriesListResource):
    """One page of ``/works/{work_id}/editions.json``."""

    path = "/works"
    model = Edition


class _AuthorWorksListResource(_EntriesListResource):
    """One page of ``/authors/{author_id}/works.json``."""

    path = "/authors"
    model = Work


class WorksResource(OpenLibraryResource[Work]):
    """Works: the ``/search.json`` index and ``/works/{olid}.json`` records.

    ``search``, ``iterate``, ``collect``, ``first``, and ``count`` read the
    search index; ``get`` and ``exists`` read the work record.
    """

    path = "/works"
    model = Work
    dialect = OPENLIBRARY_SEARCH_DIALECT

    @override
    def _search_path(self, query: str | None) -> str:
        del query
        return "/search.json"

    async def editions(
        self,
        work_id: str,
        *,
        page: int | None = None,
        page_size: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[Edition]:
        """Return one page of the editions that realize this work.

        ``work_id`` accepts the same three spellings as ``get``. The route
        reports the edition total as ``Page.total``.
        """
        bound = _EditionsListResource(
            self._client, path=f"/works/{normalize_olid(work_id)}/editions"
        )
        return await bound.search(
            page=page,
            page_size=page_size,
            on_error=on_error,
            failures=failures,
            params=params,
        )


class AuthorsResource(OpenLibraryResource[Author]):
    """Authors: the ``/search/authors.json`` index and author records."""

    path = "/authors"
    model = Author
    dialect = OPENLIBRARY_SEARCH_DIALECT

    @override
    def _search_path(self, query: str | None) -> str:
        del query
        return "/search/authors.json"

    async def works(
        self,
        author_id: str,
        *,
        page: int | None = None,
        page_size: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[Work]:
        """Return one page of the works of this author.

        ``author_id`` accepts the same three spellings as ``get``. The
        route reports the work total as ``Page.total``.
        """
        bound = _AuthorWorksListResource(
            self._client, path=f"/authors/{normalize_olid(author_id)}/works"
        )
        return await bound.search(
            page=page,
            page_size=page_size,
            on_error=on_error,
            failures=failures,
            params=params,
        )


class EditionsResource(OpenLibraryResource[Edition]):
    """Edition records: ``/books/{olid}.json``.

    The resource has no search route; search for editions through the work
    index and ``client.works.editions(work_id)``. ISBN lookups live on
    ``client.books``.
    """

    path = "/books"
    model = Edition
    dialect = OPENLIBRARY_ENTRIES_DIALECT

    search = unsupported_operation("search", use="client.works.search")
    iterate = unsupported_operation("iterate", use="client.works.search")
    collect = unsupported_operation("collect", use="client.works.search")
    first = unsupported_operation("first", use="client.works.search")
    count = unsupported_operation("count")
    batch_get = unsupported_operation("batch_get", use="client.works.search")


class BooksResource(OpenLibraryResource[Edition]):
    """Books: ISBN lookups through ``/isbn/{isbn}.json``.

    The route redirects to the edition record, so the answer is an
    :class:`~bibliofabric.openlibrary.models.Edition`. ``get`` accepts an
    ISBN-10 or ISBN-13 in any hyphenation and normalizes it to the compact
    ISBN-13 form.
    """

    path = "/isbn"
    model = Edition
    dialect = OPENLIBRARY_ENTRIES_DIALECT

    search = unsupported_operation("search", use="client.works.search")
    iterate = unsupported_operation("iterate", use="client.works.search")
    collect = unsupported_operation("collect", use="client.works.search")
    first = unsupported_operation("first", use="client.works.search")
    count = unsupported_operation("count")
    batch_get = unsupported_operation("batch_get")

    @override
    def _normalize_id(self, value: str) -> str:
        return normalize_isbn(value)


class SubjectsResource(OpenLibraryResource[Subject]):
    """Subjects: the ``/search/subjects.json`` index and subject pages.

    ``get(name)`` reads ``/subjects/{name}.json``, which answers 200 with
    an empty works list for a name Open Library does not know; ``search``
    reads the subject index. The id normalization turns ``Love`` and
    ``/subjects/love`` into the slug ``love``.
    """

    path = "/subjects"
    model = Subject
    dialect = OPENLIBRARY_SEARCH_DIALECT

    @override
    def _search_path(self, query: str | None) -> str:
        del query
        return "/search/subjects.json"

    @override
    def _normalize_id(self, value: str) -> str:
        return normalize_subject_slug(value)


__all__ = [
    "AuthorsResource",
    "BooksResource",
    "EditionsResource",
    "OpenLibraryResource",
    "SubjectsResource",
    "WorksResource",
]
