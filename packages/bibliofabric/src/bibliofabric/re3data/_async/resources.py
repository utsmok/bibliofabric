"""Resource clients for the re3data v40 routes."""

import logging
from collections.abc import Mapping, Sequence
from typing import Any, override

import httpx

from bibliofabric import Resource, unsupported_operation
from bibliofabric.exceptions import ConfigurationError
from bibliofabric.filters import serialize_filter_params

from ..dialect import RE3DATA_DIALECT
from ..models import Repository, RepositorySummary

logger = logging.getLogger(__name__)

#: Filter names the route repeats as ``<name>[]`` parameters. Multiple values
#: of one filter intersect.
_ARRAY_FILTERS = frozenset({"countries", "subjects", "types"})


def _query_pairs(query_params: Mapping[str, Any]) -> dict[str, Any]:
    """Expand comma-joined array filters for httpx.

    httpx repeats one parameter per list value, which is the array syntax
    the route expects (``countries[]=NZL&countries[]=DEU``). Comma-joined
    strings split only for the three array filters; other keys keep their
    value so that raw ``params=`` values stay verbatim.
    """
    expanded: dict[str, Any] = {}
    for key, value in query_params.items():
        name = key.removesuffix("[]")
        if name in _ARRAY_FILTERS and isinstance(value, str):
            expanded[key] = value.split(",") if value else []
        else:
            expanded[key] = value
    return expanded


def _has_filter(query_params: Mapping[str, Any]) -> bool:
    """Return whether any parameter can constrain the list route."""
    return any(
        key == RE3DATA_DIALECT.query_param or key.removesuffix("[]") in _ARRAY_FILTERS
        for key in query_params
    )


class RepositoriesResource(Resource[RepositorySummary]):
    """Client for the schema 4.0 list route (``/repositories``).

    The route serves every matching repository in one response and accepts
    no paging parameters, so ``search()`` and ``iterate()`` always cover the
    full result set. It answers HTTP 500 without a filter, so ``search()``
    raises :class:`ConfigurationError` when neither ``query``, a filter
    model, nor raw ``params`` narrow the request. Single-record lookups live
    on ``client.repository``.
    """

    path = "repositories"
    model = RepositorySummary
    dialect = RE3DATA_DIALECT

    @override
    def _build_filter_params(self, filters: Any) -> dict[str, str]:
        """Rename the three array filters to their ``<name>[]`` wire keys."""
        params = serialize_filter_params(filters)
        renamed: dict[str, str] = {}
        for key, value in params.items():
            name = key.removesuffix("[]")
            if name in _ARRAY_FILTERS:
                renamed[f"{name}[]"] = value
            else:
                renamed[key] = value
        return renamed

    @override
    async def _search_request(
        self, query: str | None, query_params: Mapping[str, Any]
    ) -> httpx.Response:
        """Send one list request with repeated array parameters."""
        del query  # the query parameter already sits in query_params
        expanded = _query_pairs(query_params)
        if not _has_filter(expanded):
            raise ConfigurationError(
                f"{type(self).__name__}.search() needs at least one filter: "
                "the v40 list route answers HTTP 500 without one. Pass "
                "query=, a Re3dataFilters model, or raw params."
            )
        return await self._client.request("GET", self.path, params=expanded)

    get = unsupported_operation("get", use="client.repository.get(id)")
    exists = unsupported_operation("exists", use="client.repository.exists(id)")
    count = unsupported_operation(
        "count", use="len() on the Page of search(); every match arrives at once"
    )
    batch_get = unsupported_operation("batch_get", use="client.repository.get(id)")

    @override
    async def first(
        self,
        filters: Any = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: Any = "raise",
        failures: list[Any] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> RepositorySummary | None:
        """Return the first matching summary, or ``None`` when there is none.

        The override drops the ``page_size=1`` default of the base
        implementation, which the route (no page-size parameter) would
        reject; an explicit ``page_size`` still forwards.
        """
        results = await self.collect(
            filters,
            limit=1,
            query=query,
            sort=sort,
            select=select,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=params,
        )
        return results[0] if results else None


class RepositoryResource(Resource[Repository]):
    """Client for the schema 4.0 detail route (``/repository/{id}``).

    ``get(id)`` returns the full repository description; 404 raises
    :class:`NotFoundError`. The route is single-record only, so every list
    operation is unsupported.
    """

    path = "repository"
    model = Repository
    dialect = RE3DATA_DIALECT

    search = unsupported_operation(
        "search", use="client.repositories.search(query=..., filters=...)"
    )
    iterate = unsupported_operation(
        "iterate", use="client.repositories.iterate(query=..., filters=...)"
    )
    count = unsupported_operation("count", use="client.repositories.search()")
    batch_get = unsupported_operation("batch_get", use="get() per id")


__all__ = ["RepositoriesResource", "RepositoryResource"]
