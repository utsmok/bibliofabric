"""Client for the Figshare collection endpoints."""

from collections.abc import Mapping
from typing import Any, override
from urllib.parse import quote

from pydantic import BaseModel

from bibliofabric import OnError, unsupported_operation
from bibliofabric.exceptions import ValidationError
from bibliofabric.paging import Page

from ..dialect import ARTICLE_ORDER_FIELDS, COLLECTION_ORDER_FIELDS
from ..ids import normalize_id
from ..models import FigshareArticle, FigshareCollection, FigshareCollectionVersionRef
from .resources import FigshareResource


class CollectionsResource(FigshareResource[FigshareCollection]):
    """Client for the public ``/collections`` endpoints.

    ``search``, ``iterate``, and ``collect`` read the POST body of
    ``/collections/search``. ``count()`` is unsupported: Figshare reports
    no totals.
    """

    path = "collections"
    model = FigshareCollection
    batch_size = 0
    order_fields = COLLECTION_ORDER_FIELDS
    search_method = "POST"

    @override
    def _search_path(self, query: str | None) -> str:
        del query
        return f"{self.path.rstrip('/')}/search"

    @override
    def _normalize_id(self, value: str) -> str:
        """Return the bare numeric id behind ``value`` (id, DOI, or URL)."""
        return normalize_id(value)

    count = unsupported_operation(
        "count",
        use="iterate() over the pages and count client-side; "
        "Figshare reports no totals",
    )

    async def articles(
        self,
        id: str | int,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        sort: str | None = None,
        page: int | None = None,
        page_size: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[FigshareArticle]:
        """List the articles of one collection, newest first.

        Each entry carries the slim article shape without ``license``;
        fetch full records through the articles resource.
        """
        return await self._list_page(
            f"{self._item_path(id)}/articles",
            model=FigshareArticle,
            filters=filters,
            sort=sort,
            order_fields=ARTICLE_ORDER_FIELDS,
            page=page,
            page_size=page_size,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    async def versions(
        self,
        id: str | int,
        *,
        page: int | None = None,
        page_size: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[FigshareCollectionVersionRef]:
        """List the versions of one collection, newest first."""
        return await self._list_page(
            f"{self._item_path(id)}/versions",
            model=FigshareCollectionVersionRef,
            page=page,
            page_size=page_size,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    async def version(self, id: str | int, version: int) -> FigshareCollection:
        """Fetch one published version of a collection as a full record."""
        response = await self._client.request(
            "GET",
            f"{self._item_path(id)}/versions/{quote(str(version), safe='')}",
        )
        return await self._validate_one(self.model, response)


__all__ = ["CollectionsResource"]
