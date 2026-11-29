"""Client for the Europe PMC ``/search`` endpoint."""

from collections.abc import AsyncIterator, Callable, Mapping, Sequence
from typing import Any, Literal, override

from pydantic import BaseModel

from bibliofabric import (
    OnError,
    attached_request,
    unsupported_operation,
    validate_model,
)
from bibliofabric.exceptions import ConfigurationError
from bibliofabric.paging import Page

from ..models import FieldsResponse, SearchResult
from ._concurrency import maybe_await
from .resources import EUROPEPMC_DIALECT, EuropepmcResourceClient

ResultType = Literal["idlist", "lite", "core"]
"""The ``resultType`` values of the search route.

``format=json`` (the default parameter of every JSON route here) is a
separate parameter from ``resultType``.
"""

_SORT_FIELDS = (
    "CITED",
    "P_PDATE_D",
    "PDATE",
    "AUTHOR_ID",
    "RELEVANCE",
)


def _check_on_error(on_error: OnError) -> None:
    if on_error not in ("raise", "skip"):
        raise ConfigurationError(
            f"on_error must be 'raise' or 'skip', got {on_error!r}."
        )


class SearchClient(EuropepmcResourceClient[SearchResult]):
    """Client for the ``/search`` endpoint.

    Europe PMC pages searches with ``cursorMark`` tokens (the framework
    walks them); ``nextCursorMark`` repeats unchanged once the result list is
    exhausted. Records come back in ``resultType=lite`` shape unless the
    caller asks for ``result_type="core"``; the model accepts both.
    """

    path = "search"
    model = SearchResult
    dialect = EUROPEPMC_DIALECT
    # The /search route serves no /search/{id} route and no HEAD variant;
    # article records live on the /article/{source}/{id} routes.
    exists = unsupported_operation("exists", use="client.articles.exists(id)")
    get = unsupported_operation("get", use="client.articles.get(id)")
    # A batch would need an id-list route; the search query can match ids.
    batch_get = unsupported_operation(
        "batch_get",
        use="client.search.search(query='(EXT_ID:id1 OR EXT_ID:id2)')",
    )

    @override
    async def search(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        result_type: ResultType = "core",
        synonym: bool = False,
        page_size: int | None = None,
        page: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[tuple[dict[str, Any], Exception]] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[SearchResult]:
        """Fetch one page of search results as a typed :class:`Page`.

        Args:
            query: Europe PMC query string (for example
                ``"DOI:10.1038/nature12373"`` or ``"cancer AND OPEN_ACCESS:Y"``).
            result_type: ``"idlist"``, ``"lite"`` (metadata scalars), or
                ``"core"`` (adds abstracts, MeSH headings, grants, full text
                URLs, and more).
            synonym: Expand query terms with MeSH synonyms.
            sort: Sort expression such as ``"CITED desc"``,
                ``["CITED", "desc"]``, or ``"P_PDATE_D asc"``.

        Returns:
            One page with ``total`` set to ``hitCount`` and ``next_cursor``
            set to ``nextCursorMark``.
        """
        sort = self._normalize_sort(sort)
        return await super().search(
            filters,
            query=query,
            sort=sort,
            select=select,
            page_size=page_size,
            page=page,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=self._extra_params(result_type, synonym=synonym, params=params),
        )

    @override
    def iterate(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        result_type: ResultType = "core",
        synonym: bool = False,
        page_size: int | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[tuple[dict[str, Any], Exception]] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> AsyncIterator[SearchResult]:
        """Iterate over all matching records, cursor page by cursor page.

        The framework stops when ``nextCursorMark`` repeats, which the API
        does once the result list is exhausted.
        """
        sort = self._normalize_sort(sort)
        return super().iterate(
            filters,
            query=query,
            sort=sort,
            select=select,
            page_size=page_size,
            limit=limit,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            on_page=on_page,
            params=self._extra_params(result_type, synonym=synonym, params=params),
        )

    async def search_post(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        result_type: ResultType = "core",
        synonym: bool = False,
        page_size: int | None = None,
        page: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[tuple[dict[str, Any], Exception]] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[SearchResult]:
        """Fetch one page of search results over ``POST /searchPOST``.

        The route is the same search as :meth:`search` with the parameters
        sent as an ``application/x-www-form-urlencoded`` body; the envelope
        and the ``cursorMark`` paging are identical. It is a read-only POST,
        so the request is retried.
        """
        _check_on_error(on_error)
        sort = self._normalize_sort(sort)
        query_params = self._search_params(
            filters=filters,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            params=self._extra_params(result_type, synonym=synonym, params=params),
        )
        response = await self._client.request(
            "POST",
            "searchPOST",
            data=query_params,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            retry=True,
        )
        body = self._client.parse_json(response)
        unwrapper = self._client.unwrapper
        results = self._validate_records(
            unwrapper.results(body),
            on_error=on_error,
            failures=failures,
            request=attached_request(response),
            response=response,
        )
        return Page(
            results=results,
            total=unwrapper.total(body),
            next_cursor=unwrapper.next_cursor(body),
            page=page,
            meta=unwrapper.meta(body),
        )

    def iterate_post(  # noqa: PLR0913 (mirrors search_post plus iterate() paging)
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        result_type: ResultType = "core",
        synonym: bool = False,
        page_size: int | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[tuple[dict[str, Any], Exception]] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> AsyncIterator[SearchResult]:
        """Iterate over all matching records over ``POST /searchPOST``.

        The route pages with ``cursorMark`` tokens exactly like the GET
        search; iteration stops when ``nextCursorMark`` repeats. ``limit``
        bounds the number of records; ``on_page(page_number, next_cursor)``
        checkpoints progress after every fetched page. ``limit=0`` sends no
        request.
        """
        _check_on_error(on_error)
        sort = self._normalize_sort(sort)
        if limit is not None and limit < 0:
            raise ConfigurationError(f"limit must be non-negative, got {limit}.")

        async def _generator() -> AsyncIterator[SearchResult]:
            current = cursor if cursor is not None else "*"
            page_number = 0
            fetched = 0
            while True:
                if limit is not None and fetched >= limit:
                    return
                page = await self.search_post(
                    filters,
                    query=query,
                    sort=sort,
                    select=select,
                    result_type=result_type,
                    synonym=synonym,
                    page_size=page_size,
                    cursor=current,
                    on_error=on_error,
                    failures=failures,
                    params=params,
                )
                page_number += 1
                next_cursor = page.next_cursor
                for record in page.results:
                    yield record
                    fetched += 1
                    if limit is not None and fetched >= limit:
                        break
                if on_page is not None:
                    await maybe_await(on_page(page_number, next_cursor))
                if limit is not None and fetched >= limit:
                    return
                if not page.results or next_cursor is None or next_cursor == current:
                    return
                current = next_cursor

        return _generator()

    async def fields(self) -> list[str]:
        """Return the searchable index terms of the ``/fields`` endpoint."""
        response = await self._client.request(
            "GET", "fields", params={"format": "json"}
        )
        body = self._client.parse_json(response)
        document = validate_model(
            FieldsResponse,
            body,
            request=attached_request(response),
            response=response,
        )
        entries = (
            document.search_term_list.search_terms
            if document.search_term_list is not None
            else None
        )
        terms = entries or []
        return [term.term for term in terms if term.term]

    @staticmethod
    def _extra_params(
        result_type: ResultType, *, synonym: bool, params: Mapping[str, Any] | None
    ) -> dict[str, Any]:
        """Merge ``resultType`` and ``synonym`` into the caller parameters."""
        extra: dict[str, Any] = {
            "resultType": result_type,
            "synonym": "true" if synonym else "false",
        }
        if params:
            extra.update(params)
        return extra

    @staticmethod
    def _normalize_sort(sort: str | Sequence[str] | None) -> str | None:
        """Validate a sort expression and return it as the API's string form.

        Sequences such as ``["CITED", "desc"]`` are joined with a space, the
        separator the API expects. Rejects expressions whose field is one
        the API would answer with an error page.
        """
        if sort is None:
            return None
        expression = (
            " ".join(sort)
            if isinstance(sort, Sequence) and not isinstance(sort, str)
            else str(sort)
        )
        words = expression.split()
        head = words[0] if words else ""
        if head not in _SORT_FIELDS:
            raise ConfigurationError(
                f"Europe PMC sort must start with one of {_SORT_FIELDS}, "
                f"got {expression!r}."
            )
        return expression


__all__ = ["ResultType", "SearchClient"]
