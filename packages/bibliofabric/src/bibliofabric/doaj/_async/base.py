"""Resource base shared by the DOAJ resources.

DOAJ differs from the bibliofabric defaults in one structural way: the
search query travels in the path (``/search/journals/{query}``) instead of
a query parameter. There is no ISSN or DOI route, so ``get()`` dispatches
by the shape of its argument: an ISSN (journals) or DOI (articles) runs a
fielded search, a ``doaj.org`` record URL or bare id goes to the record
route, which answers more fields than a search result.
"""

import logging
import re
from collections.abc import AsyncIterator, Mapping, Sequence
from typing import Any, ClassVar, Literal, override
from urllib.parse import quote

from pydantic import BaseModel

from bibliofabric import Resource, attached_request
from bibliofabric.exceptions import ConfigurationError, NotFoundError, ValidationError

from ..dialect import DOAJ_DIALECT, DOAJ_MAX_RECORDS, quote_query

logger = logging.getLogger(__name__)

#: Shape of a DOI prefix, ``10.1234/``.
_DOI_SHAPE = re.compile(r"^10\.\d{4,9}/")


def _record_id(value: str) -> str:
    """Return the record id from a bare id or the last segment of a URL."""
    value = value.strip()
    if value.lower().startswith(("http://", "https://")):
        value = value.partition("://")[2].partition("#")[0].partition("?")[0]
        value = value.rstrip("/").rsplit("/", 1)[-1].strip()
    return value


class DoajResource[E: BaseModel](Resource[E]):
    """Base client for DOAJ resources: query-in-path and shape-based ``get()``.

    ``batch_get()`` is disabled (``batch_size = 0``): DOAJ has no route
    that reads several records by id, and ``batch_get`` would silently run
    an unfiltered match-all search. ``iterate()`` and ``collect()`` stop
    cleanly at the 1000-record cap of one query; an explicit
    ``search(page=...)`` beyond the cap raises ``ConfigurationError``.
    """

    dialect = DOAJ_DIALECT
    batch_size = 0
    search_prefix: ClassVar[str]
    """Path prefix of the search route, ``search/journals`` or ``search/articles``."""
    record_path: ClassVar[str]
    """Path prefix of the record route, ``journals`` or ``articles``."""
    identifier_name: ClassVar[str]
    """The identifier ``get()`` looks records up by, ``ISSN`` or ``DOI``."""
    record_noun: ClassVar[str]
    """The record noun for error messages, ``journal`` or ``article``."""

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
    async def _iterate_pages(self, **kwargs: Any) -> AsyncIterator[E]:
        """Iterate pages, stopping cleanly at the 1000-record cap.

        DOAJ serves at most 1000 records per query. Records already yielded
        stay yielded; when the next window would pass the cap, this override
        catches the error, logs one warning, and ends the iteration instead
        of raising through the caller's loop. An explicit ``search(page=...)``
        beyond the cap still raises.
        """
        try:
            async for entity in super()._iterate_pages(**kwargs):  # noqa: UP028 (sync twin is a plain generator, where `yield from` is valid)
                yield entity
        except ConfigurationError as error:
            if "DOAJ serves the first" not in str(error):
                raise
            logger.warning(
                "%s stopped at the DOAJ %d-record cap for one query; later "
                "records match the query but the API does not serve them. "
                "Call count() first to know whether results are truncated.",
                type(self).__name__,
                DOAJ_MAX_RECORDS,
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
        search. Call :meth:`get` per id instead.
        """
        raise ConfigurationError(
            f"{type(self).__name__} has no batch route; call get(id) per id."
        )

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> E:
        """Return one record by identifier, DOAJ record id, or ``doaj.org`` URL.

        The argument is dispatched by shape:

        - An identifier of this resource (an ISSN for journals, a DOI for
          articles, in the spellings the query builders accept, including
          identifier URLs and ``doaj.org/toc/{issn}``) runs a fielded
          search and raises ``NotFoundError`` when nothing matches.
        - Any other ``doaj.org`` URL or bare hexadecimal/UUID id goes to the
          record route (``/journals/{id}``, ``/articles/{id}``), which
          answers more fields than a search result, such as ``es_type`` and
          the editorial flags in ``admin``.

        Raises ``ConfigurationError`` when ``select=`` is passed (DOAJ has
        no field selection) or the value is blank, ``NotFoundError`` when no
        record matches.
        """
        if select is not None:
            raise ConfigurationError(
                f"{type(self).__name__} does not support select=: DOAJ has no "
                "field selection parameter."
            )
        value = str(id).strip()
        if not value:
            raise ConfigurationError(
                f"{type(self).__name__}.get requires a non-empty id."
            )
        try:
            query = self._identifier_query(value)
        except ConfigurationError:
            return await self._get_record(value)
        page = await self.search(query=query, page_size=1, params=params)
        if not page.results:
            raise NotFoundError(
                f"No DOAJ {self.record_noun} with {self.identifier_name} {id!r}."
            )
        return page.results[0]

    def _identifier_query(self, value: str) -> str:
        """Return the fielded query clause for ``value``; raise otherwise.

        Each resource names its query builder (``issn_query`` or
        ``doi_query``), which raises ``ConfigurationError`` when ``value``
        has no identifier shape; :meth:`get` treats that as "not an
        identifier" and dispatches to the record route.
        """
        raise NotImplementedError

    async def _get_record(self, id: str) -> E:
        """Return the full record behind a DOAJ record id or record URL."""
        id = _record_id(id)
        if not id:
            raise ConfigurationError(
                f"{type(self).__name__}.get requires a non-empty id."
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


__all__ = ["DoajResource"]
