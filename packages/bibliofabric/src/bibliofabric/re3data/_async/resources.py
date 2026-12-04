"""Resource clients for the re3data v40 routes."""

import logging
from collections.abc import Mapping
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
    """Return whether any parameter carries a non-empty filter value."""
    for value in query_params.values():
        if value is None:
            continue
        if isinstance(value, str):
            if value.strip():
                return True
        elif isinstance(value, (list, tuple, set)):
            if any(str(item).strip() for item in value if item is not None):
                return True
        else:
            return True
    return False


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
        self,
        query: str | None,
        query_params: Mapping[str, Any],
        *,
        cursor: str | None = None,
    ) -> httpx.Response:
        """Send one list request with repeated array parameters."""
        del query, cursor  # the query sits in query_params; the route has no cursor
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
