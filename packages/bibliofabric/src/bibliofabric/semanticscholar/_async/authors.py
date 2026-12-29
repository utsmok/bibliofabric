"""Client for the Semantic Scholar author endpoints."""

from collections.abc import Mapping, Sequence
from typing import Any, override

import httpx
from pydantic import BaseModel

from bibliofabric.exceptions import ConfigurationError
from bibliofabric.paging import Page

from ..dialect import AUTHOR_BATCH_MAX_IDS, SEMANTICSCHOLAR_AUTHOR_DIALECT
from ..models import Author, Paper
from .resources import (
    SemanticScholarResource,
    fetch_list_page,
    id_path,
    request_fields,
)

#: Author fields the API removed; a request that names one answers 400.
REMOVED_AUTHOR_FIELDS = ("aliases",)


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

    def _check_fields(
        self, select: Sequence[str] | None, params: Mapping[str, Any] | None
    ) -> None:
        """Raise before any request when the call names a removed field."""
        removed = sorted(
            set(request_fields(select, params)) & set(REMOVED_AUTHOR_FIELDS)
        )
        if removed:
            raise ConfigurationError(
                f"Semantic Scholar removed the author field(s) {', '.join(removed)}; "
                "a request that names one answers HTTP 400. Drop it from select."
            )

    @override
    def _search_params(
        self,
        *,
        filters: BaseModel | Mapping[str, Any] | None,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        params: Mapping[str, Any] | None,
    ) -> dict[str, Any]:
        """Build the search params; ``select`` must not name a removed field."""
        self._check_fields(select, params)
        return super()._search_params(
            filters=filters,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            params=params,
        )

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Author:
        """Fetch one author; ``select`` must not name a removed field."""
        self._check_fields(select, params)
        return await super().get(id, select=select, params=params)

    @override
    async def _fetch_batch_chunk(
        self,
        field: str,
        chunk: list[str],
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> tuple[list[dict[str, Any]], httpx.Response]:
        """POST one batch chunk; ``select`` must not name a removed field."""
        self._check_fields(select, params)
        return await super()._fetch_batch_chunk(
            field, chunk, select=select, params=params
        )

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
