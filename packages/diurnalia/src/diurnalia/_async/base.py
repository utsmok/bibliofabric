"""Resource base shared by the DOAJ resources.

DOAJ differs from the bibliofabric defaults in one structural way: the
search query travels in the path (``/search/journals/{query}``) instead of
a query parameter. There is no ISSN or DOI route, so ``get()`` on each
resource runs a fielded search. The record routes (``/journals/{id}`` and
``/articles/{id}``) take the DOAJ record id and answer more fields than a
search result.
"""

from collections.abc import Mapping, Sequence
from typing import Any, ClassVar, override
from urllib.parse import quote

from bibliofabric import ResourceClient, attached_request
from bibliofabric.exceptions import ConfigurationError, NotFoundError, ValidationError
from pydantic import BaseModel

from ..dialect import DOAJ_DIALECT, DOAJ_MAX_RECORDS


def quote_query(query: str | None) -> str:
    """Return the path segment for a query; a missing query is match-all ``*``."""
    return quote(query, safe="") if query else "*"


class DiurnaliaResourceClient[E: BaseModel](ResourceClient[E]):
    """Base client for DOAJ resources: query-in-path and search-based ``get()``.

    ``batch_get()`` is disabled (``batch_size = 0``): DOAJ has no route
    that reads several records by id, and ``batch_get`` would silently run
    an unfiltered match-all search.
    """

    dialect = DOAJ_DIALECT
    batch_size = 0
    search_prefix: ClassVar[str]
    """Path prefix of the search route, ``search/journals`` or ``search/articles``."""
    record_path: ClassVar[str]
    """Path prefix of the record route, ``journals`` or ``articles``."""

    @override
    def search_path(self, query: str | None) -> str:
        """Return ``{search_prefix}/{quoted query}``; a missing query is ``*``.

        A query of only whitespace raises ``ConfigurationError``; pass
        ``None`` (or omit ``query=``) for the match-all query.
        """
        if isinstance(query, str):
            query = query.strip()
            if not query:
                raise ConfigurationError(
                    f"{type(self).__name__} requires a non-empty query; omit it "
                    "(or pass None) for the match-all query."
                )
        return f"{self.search_prefix}/{quote_query(query)}"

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
        params: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Build the query parameters and keep the window inside 1000 records.

        DOAJ rejects a request whose ``(page - 1) * pageSize + pageSize``
        passes record 1000 with HTTP 400, even when the start offset alone
        stays under :data:`DOAJ_MAX_OFFSET`, so the whole window is checked
        here with the page size this request will send.
        """
        if page is not None:
            size = (
                self.dialect.default_page_size
                if page_size is None
                else min(page_size, self.dialect.max_page_size)
            )
            start = (page - self.dialect.page_start) * size
            if start + size > DOAJ_MAX_RECORDS:
                raise ConfigurationError(
                    f"DOAJ serves the first {DOAJ_MAX_RECORDS} records of a query "
                    f"(page={page}, pageSize={size} reaches record "
                    f"{start + size}); request an earlier page or a smaller "
                    "pageSize."
                )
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
    def normalize_id(self, value: str) -> str:
        """Return the value unchanged; ids here are ISSNs or DOIs."""
        return value

    @override
    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when the identifier matches a record.

        Uses the search route; a query without results returns ``False``.
        """
        try:
            await self.get(str(id))
        except NotFoundError:
            return False
        return True

    async def get_by_id(self, id: str) -> E:
        """Return the full record behind a DOAJ record id.

        A search result carries the id as ``id``. The record route adds
        fields that the search result lacks, such as ``es_type`` and the
        editorial flags in ``admin``. Raises ``NotFoundError`` when no
        record has the id and ``ConfigurationError`` when the id is blank.
        """
        id = id.strip()
        if not id:
            raise ConfigurationError(
                f"{type(self).__name__}.get_by_id requires a non-empty id."
            )
        response = await self._client.request(
            "GET", f"{self.record_path}/{quote(id, safe='')}"
        )
        body = self._client.parse_json(response)
        request = attached_request(response)
        if not isinstance(body, dict):
            raise ValidationError(
                f"DOAJ answered {self.record_path} without a JSON object.",
                raw=body,
                error=ValueError(f"expected a JSON object, got {type(body).__name__}"),
                model_name=type(self.model).__name__,
                request=request,
                response=response,
            )
        return self._validate(body, request=request, response=response)


__all__ = ["DiurnaliaResourceClient", "quote_query"]
