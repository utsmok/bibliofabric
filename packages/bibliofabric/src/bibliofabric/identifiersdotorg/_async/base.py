"""Resource base shared by the Identifiers.org registry resources.

Registry routes live on a second host, so each resource declares its path
as an absolute URL; the core client passes absolute paths through
unchanged. Sorting uses the Spring ``sort=field,asc`` spelling. No
registry route reads several records by id, so ``batch_get`` is disabled.
"""

from collections.abc import Mapping, Sequence
from typing import Any, Literal, override

from pydantic import BaseModel

from bibliofabric import Page, Resource, attached_request
from bibliofabric.exceptions import ConfigurationError, ValidationError

from ..dialect import IDORG_DIALECT, spring_sort


class IdorgResource[E: BaseModel](Resource[E]):
    """Base client for the registry entities (HAL pages, absolute paths)."""

    dialect = IDORG_DIALECT
    batch_size = 0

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
        """Not supported: no registry route reads several records by id.

        Call :meth:`get` per id, or a search route, instead.
        """
        raise ConfigurationError(
            f"{type(self).__name__} has no batch route; call get(id) per id."
        )

    @override
    def _format_sort(self, sort: str | Sequence[str]) -> dict[str, str]:
        """Convert ``field:asc`` to the Spring ``sort=field,asc`` spelling.

        A sequence raises ``ConfigurationError`` because the registry reads
        one sort key per request (multi-field sorting needs repeated
        ``sort`` parameters, which the single-parameter dialect cannot
        express).
        """
        if self.dialect.sort_param is None:
            return {}
        if isinstance(sort, str):
            return {self.dialect.sort_param: spring_sort(sort)}
        raise ConfigurationError(
            f"{type(self).__name__} sorts by one field: pass a single string "
            "like 'name:asc', not a sequence."
        )

    def _search_params_for(
        self,
        route_params: Mapping[str, Any],
        *,
        page: int | None,
        page_size: int | None,
        sort: str | None,
    ) -> dict[str, Any]:
        """Merge paging, sorting, and the route's own parameters."""
        return self._search_params(
            filters=None,
            query=None,
            sort=sort,
            select=None,
            page=page,
            page_size=page_size,
            cursor=None,
            params=dict(route_params),
        )

    async def _fetch_search_route_raw(
        self,
        route: str,
        query_params: Mapping[str, Any],
        *,
        on_error: Literal["raise", "skip"],
        failures: list[ValidationError] | None,
    ) -> tuple[Page[E], int, bool]:
        """Fetch one ``search/...`` route and return ``(page, raw_count, paged)``.

        ``paged`` reports whether the body carried a HAL ``page`` block.
        """
        response = await self._client.request(
            "GET", f"{self.path}/{route}", params=dict(query_params) or None
        )
        body = self._client._parse_body(response)
        with self._unwrap_context(response):
            raw_records = list(self._unwrapper.results(body))
            results = self._validate_records(
                raw_records,
                on_error=on_error,
                failures=failures,
                request=attached_request(response),
                response=response,
            )
            total = self._unwrapper.total(body)
            meta = self._unwrapper.meta(body)
            paged = isinstance(body, dict) and isinstance(body.get("page"), dict)
        return Page(results=results, total=total, meta=meta), len(raw_records), paged

    async def _fetch_search_route(
        self,
        route: str,
        query_params: Mapping[str, Any],
        *,
        on_error: Literal["raise", "skip"],
        failures: list[ValidationError] | None,
    ) -> Page[E]:
        """Fetch one ``search/...`` route and return a typed :class:`Page`.

        The registry answers some search routes paged (with a ``page``
        block) and some unpaged; both shapes read through the same
        unwrapper, and an unpaged answer reports ``total=None``.
        """
        page, _, _ = await self._fetch_search_route_raw(
            route, query_params, on_error=on_error, failures=failures
        )
        return page

    async def _fetch_all(
        self,
        route: str,
        route_params: Mapping[str, Any],
        *,
        sort: str | None = None,
        on_error: Literal["raise", "skip"] = "raise",
        failures: list[ValidationError] | None = None,
    ) -> list[E]:
        """Return every record of a paged search route as one list.

        The registry caps one page at :data:`REGISTRY_MAX_PAGE_SIZE`
        records, which covers most routes in a single request; the loop
        keeps asking until the reported total or an empty page ends it.
        An unpaged answer (no ``page`` block) ends the walk after one
        request: the route ignores paging parameters, so asking again
        would return the same records forever.
        """
        records: list[E] = []
        seen_raw = 0
        page = self.dialect.page_start
        while True:
            results, raw_count, paged = await self._fetch_search_route_raw(
                route,
                self._search_params_for(
                    route_params,
                    page=page,
                    page_size=self.dialect.max_page_size,
                    sort=sort,
                ),
                on_error=on_error,
                failures=failures,
            )
            records.extend(results)
            seen_raw += raw_count
            if not paged:
                return records
            full_page = raw_count >= self.dialect.max_page_size
            done = (
                raw_count == 0
                or (results.total is not None and seen_raw >= results.total)
                or (results.total is None and not full_page)
            )
            if done:
                return records
            page += 1


__all__ = ["IdorgResource"]
