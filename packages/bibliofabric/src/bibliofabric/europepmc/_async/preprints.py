"""Client for Europe PMC preprint searches."""

from collections.abc import AsyncIterator, Callable, Mapping, Sequence
from typing import Any, override

from pydantic import BaseModel

from bibliofabric import OnError, unsupported_operation
from bibliofabric.exceptions import ConfigurationError, NotFoundError, ValidationError
from bibliofabric.paging import Page

from ..models import SearchResult
from .articles import ArticlesResource, split_article_id
from .search import ResultType, SearchResource

PPR_SOURCE = "SRC:PPR"


def _ppr_id(id: str | int) -> str:
    """Return the combined ``PPR:<accession>`` id for a preprint id.

    Accepts the bare accession (``PPR1380554``), the combined forms
    (``PPR:PPR1380554``, ``PPR/PPR1380554``), and a copied Europe PMC
    preprint URL. A combined id with another source raises
    :class:`~bibliofabric.exceptions.ConfigurationError`: journal articles
    belong to ``client.articles.get(id)``.
    """
    text = str(id).strip()
    if not text:
        raise ConfigurationError("A preprint id must be non-empty.")
    if ":" in text or "/" in text:
        source, bare = split_article_id(text)
        if source != "PPR":
            raise ConfigurationError(
                f"PreprintsResource.get expects a PPR id, got {text!r} "
                f"(source {source}); use client.articles.get(id) for "
                "journal articles."
            )
        return f"PPR:{bare}"
    return f"PPR:{text}"


class PreprintsResource(SearchResource):
    """Client for preprint records in Europe PMC.

    Europe PMC indexes preprints under the ``PPR`` source; they surface
    through the same ``/search`` route. The client adds ``SRC:PPR`` to every
    query so callers search the preprint subset only, on every entry point
    (``search``, ``iterate``, ``count``, ``search_post``, ``iterate_post``).
    ``get()`` and ``exists()`` fetch a single preprint through the article
    route with the ``PPR`` source.
    """

    # A batch route does not exist for preprint records; get() fetches one.
    batch_get = unsupported_operation("batch_get", use="get() per id")

    # The parent marks get()/exists() as unsupported; this resource serves
    # both through the article route, which ty cannot express as a valid
    # override of a Callable[..., NoReturn] base.
    @override
    async def get(  # ty: ignore[incompatible-method-override]
        self,
        id: str | int,
        *,
        params: Mapping[str, Any] | None = None,
        **kwargs: Any,
    ) -> SearchResult:
        """Fetch one preprint record as ``resultType=core``.

        The search route serves no single record, so this goes through the
        article route with the ``PPR`` source.

        Args:
            id: Preprint accession in any accepted form: the bare accession
                (``PPR1380554``), the combined forms (``PPR:PPR1380554``,
                ``PPR/PPR1380554``), or a copied Europe PMC preprint URL.
            params: Extra query parameters for the article route.

        Raises:
            ConfigurationError: when the id names another source (use
                ``client.articles.get(id)`` for journal articles).
        """
        return await ArticlesResource(self._client).get(
            _ppr_id(id), params=params, **kwargs
        )

    @override
    async def exists(self, id: str | int) -> bool:  # ty: ignore[incompatible-method-override]
        """Return ``True`` when the preprint exists; 404 returns ``False``."""
        try:
            await self.get(id)
        except NotFoundError:
            return False
        return True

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
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[SearchResult]:
        """Fetch one page of preprint search results."""
        return await super().search(
            filters,
            query=self._ppr_query(query),
            sort=sort,
            select=select,
            result_type=result_type,
            synonym=synonym,
            page_size=page_size,
            page=page,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=params,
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
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> AsyncIterator[SearchResult]:
        """Iterate over all matching preprints, cursor page by cursor page."""
        return super().iterate(
            filters,
            query=self._ppr_query(query),
            sort=sort,
            select=select,
            result_type=result_type,
            synonym=synonym,
            page_size=page_size,
            limit=limit,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            on_page=on_page,
            params=params,
        )

    @override
    async def count(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> int:
        """Count the preprint records matching the query."""
        return await super().count(filters, query=self._ppr_query(query), params=params)

    @override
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
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[SearchResult]:
        """Fetch one page of preprint search results over ``POST /searchPOST``."""
        return await super().search_post(
            filters,
            query=self._ppr_query(query),
            sort=sort,
            select=select,
            result_type=result_type,
            synonym=synonym,
            page_size=page_size,
            page=page,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    @staticmethod
    def _ppr_query(query: str | None) -> str | None:
        """Constrain a query to the preprint source.

        The caller query is parenthesized so its ``OR`` branches cannot
        escape the ``SRC:PPR AND`` prefix.
        """
        if not query:
            return PPR_SOURCE
        return f"{PPR_SOURCE} AND ({query})"


__all__ = ["PPR_SOURCE", "PreprintsResource"]
