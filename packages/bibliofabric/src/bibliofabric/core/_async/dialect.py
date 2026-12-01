"""The CORE resource base: shared search route behavior.

Every CORE entity searches through the shared ``/search/{entityType}``
route: ``GET`` with a trailing slash per the published document, or the
equivalent ``POST`` body route without it. CORE requires a ``q`` value on
every search, pages by ``offset`` and ``limit``, and publishes no batch
route.
"""

from collections.abc import Mapping, Sequence
from typing import Any, ClassVar, override
from urllib.parse import quote

from pydantic import BaseModel

from bibliofabric import ConfigurationError, Resource, validate_model
from bibliofabric._async.resources import _check_on_error, attached_request
from bibliofabric.exceptions import ValidationError
from bibliofabric.paging import Page

from ..dialect import CORE_DIALECT


class CoreResource[E: BaseModel](Resource[E]):
    """Base client for the CORE resources that search the shared route."""

    dialect = CORE_DIALECT
    #: CORE publishes no batch route; ids are fetched one by one.
    batch_size = 0
    entity_type: ClassVar[str]

    def _quoted_id(self, id: str | int) -> str:
        """Normalize ``id``, reject blank values, and URL-quote it for a path."""
        normalized = self._normalize_id(str(id)).strip()
        if not normalized:
            raise ConfigurationError(f"{type(self).__name__} requires a non-empty id.")
        return quote(normalized, safe="")

    def _validate_children[M: BaseModel](
        self,
        records: list[Any],
        model: type[M],
        *,
        on_error: Any,
        failures: list[ValidationError] | None,
        request: Any,
        response: Any,
    ) -> list[M]:
        """Validate child records of another entity type than ``self.model``."""
        _check_on_error(on_error)
        results: list[M] = []
        for entry in records:
            try:
                results.append(
                    validate_model(model, entry, request=request, response=response)
                )
            except ValidationError as error:
                if on_error == "raise":
                    raise
                if failures is not None:
                    failures.append(error)
        return results

    @override
    def _search_path(self, query: str | None) -> str:
        if not query:
            raise ConfigurationError(
                f"{type(self).__name__} requires a query: the CORE search "
                'route has no unfiltered listing. Pass query="...".'
            )
        return f"search/{self.entity_type}/"

    async def search_post(
        self,
        *,
        query: str,
        offset: int | None = None,
        page_size: int | None = None,
        stats: bool | None = None,
        on_error: Any = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[E]:
        """Fetch one page of search results over ``POST /search/{entityType}``.

        The route is the same search as :meth:`search` with the parameters
        sent as a JSON body, which the CORE documents recommend for long or
        complex queries. ``offset`` is the raw route offset, not a page
        number. It is a read-only POST, so the request is retried.
        """
        _check_on_error(on_error)
        body = self._post_search_body(
            query, offset=offset, page_size=page_size, stats=stats, params=params
        )
        response = await self._client.request(
            "POST", f"search/{self.entity_type}", json=body, retry=True
        )
        parsed = self._client._parse_body(response)
        with self._unwrap_context(response):
            results = self._validate_records(
                self._unwrapper.results(parsed),
                on_error=on_error,
                failures=failures,
                request=attached_request(response),
                response=response,
            )
            return Page(
                results=results,
                total=self._unwrapper.total(parsed),
                next_cursor=None,
                page=None,
                meta=self._unwrapper.meta(parsed),
            )

    def _post_search_body(
        self,
        query: str,
        *,
        offset: int | None,
        page_size: int | None,
        stats: bool | None,
        params: Mapping[str, Any] | None,
    ) -> dict[str, Any]:
        """Build the JSON body of a POST search with native value types.

        The GET search sends the same keys as query parameters, where every
        value is a string; the POST route expects integers and booleans.
        """
        if not query:
            raise ConfigurationError(
                f"{type(self).__name__} requires a query: the CORE search "
                'route has no unfiltered listing. Pass query="...".'
            )
        size = self.dialect.default_page_size
        if page_size is not None:
            if page_size < 1:
                raise ConfigurationError(
                    f"page_size must be at least 1, got {page_size}."
                )
            size = min(page_size, self.dialect.max_page_size)
        if offset is not None and offset < 0:
            raise ConfigurationError(f"offset must be non-negative, got {offset}.")
        max_offset = self.dialect.max_offset
        if max_offset is not None and offset is not None and offset > max_offset:
            raise ConfigurationError(
                f"Requested offset {offset} exceeds QueryDialect.max_offset "
                f"({max_offset})."
            )
        body: dict[str, Any] = {"q": query, "limit": size}
        if offset is not None:
            body["offset"] = offset
        if stats is not None:
            body["stats"] = stats
        if params is not None:
            body.update(params)
        return body

    async def aggregate(
        self,
        *,
        query: str | None = None,
        sort: str | None = None,
        exclude: Sequence[str] | None = None,
        filters: str | Mapping[str, Any] | Sequence[Any] | None = None,
        search_fields: str | None = None,
        limit: int | None = None,
        offset: int | None = None,
        measure: bool | None = None,
        raw_stats: bool | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Run an aggregation over a search: summarised counts, no records.

        The route answers the search envelope with the statistics attached
        instead of result records; the shape of those statistics is not
        fixed in the published document, so the raw JSON body comes back.
        """
        body: dict[str, Any] = {"stats": True}
        if query is not None:
            body["q"] = query
        if sort is not None:
            body["sort"] = sort
        if exclude is not None:
            body["exclude"] = list(exclude)
        if filters is not None:
            body["filter"] = filters
        if search_fields is not None:
            body["search_fields"] = search_fields
        if limit is not None:
            body["limit"] = limit
        if offset is not None:
            body["offset"] = offset
        if measure is not None:
            body["measure"] = measure
        if raw_stats is not None:
            body["raw_stats"] = raw_stats
        if params is not None:
            body.update(params)
        response = await self._client.request(
            "POST", f"search/{self.entity_type}/aggregate", json=body, retry=True
        )
        return self._client._parse_body(response)


__all__ = ["CoreResource"]
