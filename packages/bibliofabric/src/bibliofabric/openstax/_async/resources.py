"""Resource clients for the OpenStax book catalog.

Async modules are the single source of truth;
``scripts/unasync.py`` generates the ``_sync/`` twins.
"""

from collections.abc import Mapping
from typing import Any, override

from bibliofabric import Resource, unsupported_operation
from bibliofabric.exceptions import ConfigurationError

from ..dialect import BOOK_PAGE_TYPE, OPENSTAX_DIALECT
from ..filters import BookFilters
from ..models import Book


class BooksResource(Resource[Book]):
    """Books: the ``/pages/?type=books.Book`` listing and page records.

    ``search``, ``iterate``, ``collect``, ``first``, and ``count`` read the
    listing with ``limit``/``offset`` paging; ``get`` reads one page by its
    numeric CMS id. ``by_slug`` reads one page by its public slug, which
    the API serves through a ``slug`` filter on the listing. Subject pages
    are not a page type of this API; subjects ride on the book record in
    ``book_subjects``, ``k12book_subjects``, and ``book_categories``.
    """

    path = "/pages/"
    model = Book
    dialect = OPENSTAX_DIALECT
    batch_size = 0  # The API has no route that returns many pages by id.

    batch_get = unsupported_operation("batch_get", use="get per id")

    @override
    def _default_params(self) -> Mapping[str, Any]:
        return {"type": BOOK_PAGE_TYPE}

    @override
    def _item_path(self, id: str | int) -> str:
        return f"/pages/{self._normalize_id(str(id))}/"

    @override
    def _normalize_id(self, value: str) -> str:
        try:
            return str(int(value))
        except ValueError as error:
            raise ConfigurationError(
                "OpenStax page ids are numeric; fetch a book by its slug "
                f"through books.by_slug({value!r})."
            ) from error

    async def by_slug(self, slug: str) -> Book | None:
        """Return the book with this slug, or ``None`` when there is none.

        The CMS has no slug lookup route, so this reads the listing with a
        ``slug`` filter. Slugs are unique among live book pages; a retired
        or translated page may share a slug with another, and the first
        answer wins.
        """
        return await self.first(filters=BookFilters(slug=slug))


__all__ = ["BooksResource"]
