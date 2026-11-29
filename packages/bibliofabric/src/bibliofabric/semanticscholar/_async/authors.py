"""Client for the Semantic Scholar author endpoints."""

from collections.abc import Mapping, Sequence
from typing import Any, override

from bibliofabric.paging import Page

from ..dialect import AUTHOR_BATCH_MAX_IDS, SEMANTICSCHOLAR_AUTHOR_DIALECT
from ..models import Author, Paper
from .resources import SemanticScholarResource, fetch_list_page, id_path


class AuthorsResource(SemanticScholarResource[Author]):
    """Client for the ``/author`` routes.

    ``get``, ``search``, ``iterate``, ``collect``, ``first``, ``count``,
    and ``exists`` come from the resource base; ``select`` names the
    returned fields everywhere and travels as the API's ``fields``
    parameter. A search page holds up to 1000 authors, and the search
    window (``offset + page_size``) must stay below 10,000; the author
    API has no bulk route, so larger harvests are not possible upstream.
    """

    path = "author"
    model = Author
    batch_size = AUTHOR_BATCH_MAX_IDS
    id_field = "author_id"
    dialect = SEMANTICSCHOLAR_AUTHOR_DIALECT

    @override
    def _search_path(self, query: str | None) -> str:
        """Return ``author/search``; the query always travels on the search route."""
        return "author/search"

    async def papers(
        self,
        id: str,
        *,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        offset: int | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[Paper]:
        """Fetch one page of the papers written by author ``id``.

        The route serves at most the most recent 10,000 papers.
        ``page.next_cursor`` is the next offset, or ``None`` on the last
        page. ``params`` adds query parameters the method does not name,
        such as ``publicationDateOrYear`` (``2020:2021``).
        """
        return await fetch_list_page(
            self._client,
            f"author/{id_path(id)}/papers",
            Paper,
            select=select,
            page_size=page_size,
            offset=offset,
            extra_params=params,
        )
