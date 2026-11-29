"""Client for the Semantic Scholar author endpoints."""

from collections.abc import Mapping, Sequence
from typing import Any, override

from pydantic import BaseModel

from bibliofabric import OnError, attached_request, validate_model
from bibliofabric.exceptions import ConfigurationError
from bibliofabric.paging import Page

from ..dialect import AUTHOR_BATCH_MAX_IDS, SEMANTICSCHOLAR_AUTHOR_DIALECT
from ..models import Author, Paper
from .resources import (
    SemanticScholarResourceClient,
    batch_records,
    fetch_list_page,
    id_path,
)


class AuthorsClient(SemanticScholarResourceClient[Author]):
    """Client for the ``/author`` routes.

    ``get``, ``search``, ``iterate``, ``collect``, ``first``, ``count``,
    and ``exists`` come from the resource base; ``fields`` is the
    ``select`` argument everywhere. A search page holds up to 1000
    authors.
    """

    path = "author"
    model = Author
    batch_size = AUTHOR_BATCH_MAX_IDS
    dialect = SEMANTICSCHOLAR_AUTHOR_DIALECT

    @override
    def search_path(self, query: str | None) -> str:
        """Return ``author/search``; the query always travels on the search route."""
        return "author/search"

    @override
    async def search(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[tuple[dict[str, Any], Exception]] | None = None,
        params: Mapping[str, Any] | None = None,
        fields: Sequence[str] | None = None,
    ) -> Page[Author]:
        """Fetch one page of authors matching ``query``.

        ``fields`` selects the returned fields (the API's ``fields``
        parameter; the same list ``select`` accepts).
        """
        return await super().search(
            filters,
            query=query,
            sort=sort,
            select=fields if fields is not None else select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    async def papers(
        self,
        id: str,
        *,
        fields: Sequence[str] | None = None,
        limit: int | None = None,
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
            fields=fields,
            limit=limit,
            offset=offset,
            extra_params=params,
        )

    async def batch(
        self,
        ids: Sequence[str],
        *,
        fields: Sequence[str] | None = None,
    ) -> list[Author]:
        """Fetch many authors in one or more ``POST /author/batch`` calls.

        Ids use the same forms as :meth:`get`; a semanticscholar.org author
        URL reduces to its trailing numeric id. Blank ids raise
        :class:`ConfigurationError`. The API answers ``null`` for unknown
        ids; those entries are dropped. Requests chunk at 1000 ids (the
        API maximum) and are sent with retries.
        """
        cleaned = [self.normalize_id(raw_id) for raw_id in ids]
        if not all(cleaned):
            raise ConfigurationError("Each id must be a non-empty string.")
        results: list[Author] = []
        keys = list(dict.fromkeys(cleaned))
        if not keys:
            return results
        for start in range(0, len(keys), AUTHOR_BATCH_MAX_IDS):
            chunk = keys[start : start + AUTHOR_BATCH_MAX_IDS]
            params: dict[str, Any] | None = (
                {"fields": ",".join(fields)} if fields else None
            )
            response = await self._client.request(
                "POST",
                "author/batch",
                params=params,
                json={"ids": chunk},
                retry=True,
            )
            body = self._client.parse_json(response)
            results.extend(
                validate_model(
                    Author,
                    record,
                    request=attached_request(response),
                    response=response,
                )
                for record in batch_records(response, body, "author/batch")
            )
        return results
