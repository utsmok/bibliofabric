"""Resource base shared by the Dataverse resources.

Dataverse differs from the bibliofabric defaults in three ways: paging
travels in a zero-based ``start`` offset (or ``limit``/``offset`` on the
dataset routes), sorting splits into ``sort`` and ``order``, and datasets
and files carry two route spellings, one for the numeric id and one for
the persistent id behind the ``:persistentId`` segment.
"""

from collections.abc import Sequence
from typing import Any, override

from pydantic import BaseModel

from bibliofabric import Resource

from ..dialect import DATAVERSE_DIALECT, parse_search_sort
from ..ids import is_persistent_id, normalize_persistent_id


def identifier_route(value: str | int) -> tuple[str, dict[str, str]]:
    """Return the path segment and query parameters that address ``value``.

    A ``doi:``/``hdl:`` value (or resolver URL) rides the
    ``:persistentId`` route spelling with the ``persistentId`` query
    parameter; a numeric value rides the plain route with no extra
    parameter.
    """
    text = str(value).strip()
    if is_persistent_id(text):
        return ":persistentId", {"persistentId": normalize_persistent_id(text)}
    return text, {}


class DataverseResource[E: BaseModel](Resource[E]):
    """Base client for Dataverse resources: the shared query dialect."""

    dialect = DATAVERSE_DIALECT

    @override
    def _format_sort(self, sort: str | Sequence[str]) -> dict[str, str]:
        """Build the ``sort``/``order`` pair the search API expects."""
        return parse_search_sort(sort)

    @staticmethod
    def _flag(value: Any) -> dict[str, str]:
        """Return the ``true``/``false`` query spelling of a switch."""
        if value is None:
            return {}
        return {"value": "true" if value else "false"}


__all__ = ["DataverseResource", "identifier_route"]
