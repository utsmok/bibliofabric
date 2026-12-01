"""Client for the NASA ADS search endpoints."""

from collections.abc import AsyncIterator, Callable, Mapping, Sequence
from typing import Any, override

from pydantic import BaseModel

from bibliofabric import (
    ConfigurationError,
    OnError,
    Page,
    ValidationError,
    unsupported_operation,
)
from bibliofabric.exceptions import NotFoundError

from ..dialect import DEFAULT_SELECT_FIELDS, MAX_BIBCODES_PER_REQUEST, NASADS_DIALECT
from ..models import Doc
from .resources import NasAdsResource

_BIGQUERY_FIELD = "bibcode"
_BIGQUERY_CONTENT_TYPE = "big-query/csv"


def _check_bibcodes(bibcodes: Sequence[str], route: str) -> list[str]:
    """Validate and normalize the bibcodes of one batch route request."""
    if isinstance(bibcodes, str):
        raise ConfigurationError(
            f"{route}() expects a sequence of bibcodes, not a bare string; "
            "pass [bibcode] instead."
        )
    normalized = [bibcode.strip() for bibcode in bibcodes]
    if not normalized or not all(normalized):
        raise ConfigurationError(f"{route}() needs at least one non-empty bibcode.")
    if len(normalized) > MAX_BIBCODES_PER_REQUEST:
        raise ConfigurationError(
            f"{route}() accepts at most {MAX_BIBCODES_PER_REQUEST} bibcodes "
            f"per request, got {len(normalized)}."
        )
    return normalized


class RecordsResource(NasAdsResource[Doc]):
    """Client for the ``search/query`` and ``search/bigquery`` endpoints."""

    path = "search/query"
    model = Doc
    dialect = NASADS_DIALECT

    exists = unsupported_operation("exists", use="get()")
    batch_get = unsupported_operation("batch_get", use="bigquery()")

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Doc:
        """Fetch one record by bibcode; an unknown bibcode raises
        :class:`NotFoundError`.

        The API has no single-record route, so the lookup is a ``q=bibcode:``
        search. Without ``select``, the request asks for the common
        bibliographic fields; pass ``select=`` for a different projection.
        """
        bibcode = self._normalize_id(str(id))
        if not bibcode:
            raise ConfigurationError("get() requires a non-empty bibcode.")
        fields = list(select) if select is not None else list(DEFAULT_SELECT_FIELDS)
        escaped = bibcode.replace("\\", "\\\\").replace('"', '\\"')
        page = await self.search(
            query=f'bibcode:"{escaped}"',
            select=fields,
            page_size=1,
            params=params,
        )
        if not page.results:
            raise NotFoundError(f"No ADS record found for bibcode {bibcode!r}.")
        return page.results[0]

    @override
    def iterate(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> AsyncIterator[Doc]:
        """Yield matching records using cursorMark paging.

        Solr requires a deterministic ``sort`` containing the unique key
        when ``cursorMark`` is used, so ``sort`` defaults to ``"id asc"``
        when omitted.
        """
        effective_sort = "id asc" if sort is None else sort
        return super().iterate(
            filters,
            query=query,
            sort=effective_sort,
            select=select,
            page_size=page_size,
            limit=limit,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            on_page=on_page,
            params=params,
        )

    async def bigquery(
        self,
        bibcodes: Sequence[str],
        *,
        query: str = "*:*",
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[Doc]:
        """Search a list of up to 2,000 bibcodes through ``search/bigquery``.

        The list of bibcodes filters the results of ``query``; the default
        ``q=*:*`` returns the bibcodes themselves. The API applies its
        default ``rows`` of 10 regardless of the list size, so the request
        asks for as many rows as bibcodes unless ``page_size`` says
        otherwise. ADS allows about 100 bigquery requests per day.
        """
        normalized = _check_bibcodes(bibcodes, "bigquery")
        query_params = self._search_params(
            filters=None,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size if page_size is not None else len(normalized),
            cursor=None,
            params=params,
        )
        body = f"{_BIGQUERY_FIELD}\n" + "\n".join(normalized)
        response = await self._client.request(
            "POST",
            "search/bigquery",
            params=query_params,
            content=body,
            headers={"Content-Type": _BIGQUERY_CONTENT_TYPE},
            retry=True,
        )
        parsed = self._client._parse_body(response)
        with self._unwrap_context(response):
            results = self._validate_records(
                self._unwrapper.results(parsed),
                on_error="raise",
                failures=None,
                response=response,
            )
            total = self._unwrapper.total(parsed)
            next_cursor = self._next_cursor(response, parsed)
            meta = self._unwrapper.meta(parsed)
        return Page(
            results=results,
            total=total,
            next_cursor=next_cursor,
            page=page,
            meta=meta,
        )


__all__ = ["RecordsResource"]
