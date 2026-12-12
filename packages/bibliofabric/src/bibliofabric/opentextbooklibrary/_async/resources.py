"""Resource base shared by the Open Textbook Library resources.

The Open Textbook Library serves JSON under ``.json`` paths and repeats the
``licenses`` and ``formats`` filters as ``<name>[]`` parameters. The base
adds the ``.json`` suffix to search and item paths and expands the two
array filters into repeated parameters.
"""

from collections.abc import Mapping
from typing import Any, override

import httpx
from pydantic import BaseModel

from bibliofabric import Resource
from bibliofabric.exceptions import ConfigurationError
from bibliofabric.filters import serialize_filter_params

from ..dialect import OTL_DIALECT

#: Filter names the routes repeat as ``<name>[]`` parameters. Multiple
#: values of one filter OR; the API ignores the bare singular form of
#: ``licenses``.
_ARRAY_FILTERS = frozenset({"licenses", "formats"})


def _query_pairs(query_params: Mapping[str, Any]) -> dict[str, Any]:
    """Expand comma-joined array filters for httpx.

    httpx repeats one parameter per list value, which is the array syntax
    the routes expect (``licenses[]=Attribution&licenses[]=Attribution-ShareAlike``).
    A single value also becomes a one-item list, because the API ignores a
    bare ``licenses=Attribution`` parameter. Other keys keep their value so
    that raw ``params=`` values stay verbatim.
    """
    expanded: dict[str, Any] = {}
    for key, value in query_params.items():
        name = key.removesuffix("[]")
        if name in _ARRAY_FILTERS and isinstance(value, str) and value:
            expanded[key] = value.split(",")
        else:
            expanded[key] = value
    return expanded


class OpenTextbookLibraryResource[E: BaseModel](Resource[E]):
    """Base client for Open Textbook Library resources: paths and filters."""

    dialect = OTL_DIALECT

    @override
    def _search_path(self, query: str | None) -> str:
        """Return the list route; every JSON route ends in ``.json``."""
        return f"{self.path}.json"

    @override
    def _item_path(self, id: str | int) -> str:
        """Return the single-record route with its ``.json`` suffix."""
        return f"{super()._item_path(id)}.json"

    @override
    def _build_filter_params(
        self, filters: BaseModel | Mapping[str, Any] | None
    ) -> dict[str, str]:
        """Rename ``licenses`` and ``formats`` to their ``<name>[]`` wire keys.

        The serializer joins sequence values with commas; :meth:`_search_request`
        splits them again into repeated parameters.
        """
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
        del query, cursor  # the query sits in query_params; the API has no cursor
        return await self._client.request(
            "GET", self._search_path(None), params=_query_pairs(query_params)
        )


def _subject_path(subject_id: str | int) -> str:
    """Return the ``subjects/<id>`` path fragment for one subject id."""
    if isinstance(subject_id, str):
        if not subject_id.strip() or not subject_id.strip().isdigit():
            raise ConfigurationError(
                f"Open Textbook Library subject ids are integers, got {subject_id!r}."
            )
        subject_id = int(subject_id)
    return f"subjects/{subject_id}"


__all__ = ["OpenTextbookLibraryResource"]
