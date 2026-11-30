"""Shared constants and the resource base of the BASE client."""

from collections.abc import Mapping, Sequence
from typing import Any

from pydantic import BaseModel

from bibliofabric import Resource
from bibliofabric.exceptions import ConfigurationError
from bibliofabric.filters import serialize_filter_params

from ..dialect import BASE_DIALECT, BASE_SEARCH_PATH, SORT_FIELDS

_SORT_DIRECTIONS = frozenset({"asc", "desc"})
_SORT_TOKENS = 2  # field and direction


class BaseResource[E: BaseModel](Resource[E]):
    """Base client for BASE resources: ``func=PerformSearch`` list requests.

    Filters map to the facet-refinement parameters ``f_<field>``, and
    ``sort`` accepts ``"dcyear desc"``, ``"dcyear:desc"``, or
    ``["dcyear", "desc"]`` against the fields the Interface Guide marks as
    sortable. Without ``sort`` the interface sorts by relevance.
    """

    path = BASE_SEARCH_PATH
    dialect = BASE_DIALECT

    def _default_params(self) -> dict[str, str]:
        """Parameters sent with every list request of this resource."""
        return {"func": "PerformSearch"}

    def _build_filter_params(
        self, filters: BaseModel | Mapping[str, Any] | None
    ) -> dict[str, str]:
        """Prefix every filter key with ``f_`` for facet refinement."""
        return {
            f"f_{key}": value for key, value in serialize_filter_params(filters).items()
        }

    def _format_sort(self, sort: str | Sequence[str]) -> dict[str, str]:
        """Send ``sortby`` as ``<field> asc|desc``."""
        raw = sort if isinstance(sort, str) else " ".join(str(part) for part in sort)
        parts = raw.replace(":", " ").split()
        expected = (
            "a sort order names one field "
            f"({', '.join(sorted(SORT_FIELDS))}) and one direction (asc or desc)"
        )
        if len(parts) != _SORT_TOKENS or parts[1] not in _SORT_DIRECTIONS:
            raise ConfigurationError(f"Cannot read the sort order {raw!r}: {expected}.")
        field, direction = parts
        if field not in SORT_FIELDS:
            raise ConfigurationError(f"{field!r} is not a sortable field; {expected}.")
        return {"sortby": f"{field} {direction}"}


__all__ = ["BaseResource"]
