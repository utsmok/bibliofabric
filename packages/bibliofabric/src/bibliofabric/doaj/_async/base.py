"""Resource base shared by the DOAJ resources.

DOAJ differs from the bibliofabric defaults in one structural way: the
search query travels in the path (``/search/journals/{query}``) instead of
a query parameter. There is no ISSN or DOI route, so ``get()`` on each
resource runs a fielded search. The record routes (``/journals/{id}`` and
``/articles/{id}``) take the DOAJ record id and answer more fields than a
search result.
"""

import re
from collections.abc import Mapping, Sequence
from typing import Any, ClassVar, Literal, override
from urllib.parse import quote

from pydantic import BaseModel

from bibliofabric import Resource, attached_request
from bibliofabric.exceptions import ConfigurationError, NotFoundError, ValidationError

from ..dialect import DOAJ_DIALECT, DOAJ_MAX_RECORDS
from ..filters import ISSN_SHAPE

#: Shape of a DOI prefix, ``10.1234/``.
_DOI_SHAPE = re.compile(r"^10\.\d{4,9}/")


def quote_query(query: str | None) -> str:
    """Return the path segment for a query; a missing query is match-all ``*``."""
    return quote(query, safe="") if query else "*"


def _record_id(value: str) -> str:
    """Return the record id from a bare id or the last segment of a URL."""
    value = value.strip()
    if value.lower().startswith(("http://", "https://")):
        value = value.partition("://")[2].partition("#")[0].partition("?")[0]
        value = value.rstrip("/").rsplit("/", 1)[-1].strip()
    return value


class DoajResource[E: BaseModel](Resource[E]):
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
    def _search_path(self, query: str | None) -> str:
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
    def _normalize_id(self, value: str) -> str:
        """Return the value unchanged; ids here are ISSNs or DOIs."""
        return value

    @override
    async def batch_get(
        self,
        ids: Sequence[str],
        *,
        field: str = "id",
        select: Sequence[str] | None = None,
        batch_size: int | None = None,
        concurrency: int | None = None,
        on_error: Literal["raise", "skip"] = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> dict[str, E]:
        """Not supported: DOAJ has no route that reads several records by id.

        The generic ``batch_get`` would silently run an unfiltered match-all
        search. Call :meth:`get_by_id` (or :meth:`get` for ISSN and DOI
        lookups) per id instead.
        """
        raise ConfigurationError(
            f"{type(self).__name__} has no batch route; call get_by_id(id) "
            "(or get(identifier) for ISSN and DOI lookups) per id."
        )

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

        The record id is the hexadecimal ``id`` of a search result, such as
        ``2fdf1470373343b7bd4f825179c685f5``; a ``doaj.org`` URL is accepted
        and its last path segment is taken. A search result carries fewer
        fields than the record route answers, such as ``es_type`` and the
        editorial flags in ``admin``. An ISSN or a DOI is not a record id:
        passing one raises ``ConfigurationError`` that points to
        :meth:`get`, before any request. Raises ``NotFoundError`` when no
        record has the id and ``ConfigurationError`` when the id is blank.
        """
        id = _record_id(id)
        if not id:
            raise ConfigurationError(
                f"{type(self).__name__}.get_by_id requires a non-empty id."
            )
        if ISSN_SHAPE.match(id):
            raise ConfigurationError(
                f"{id!r} is an ISSN, not a DOAJ record id; call get({id!r}) "
                "to look the journal up by identifier."
            )
        if _DOI_SHAPE.match(id):
            raise ConfigurationError(
                f"{id!r} is a DOI, not a DOAJ record id; call get({id!r}) "
                "to look the article up by identifier."
            )
        response = await self._client.request(
            "GET", f"{self.record_path}/{quote(id, safe='')}"
        )
        body = self._client._parse_body(response)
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


__all__ = ["DoajResource", "quote_query"]
