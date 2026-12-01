"""Client for the Dataverse collection (dataverse) endpoints."""

from collections.abc import Mapping, Sequence
from typing import Any, override
from urllib.parse import quote

from bibliofabric import attached_request, unsupported_operation, validate_model
from bibliofabric.exceptions import APIError, ConfigurationError

from ..ids import normalize_dataverse_alias
from ..models import Dataverse, DataverseContent, Facet
from .resources import DataverseResource


class DataversesResource(DataverseResource[Dataverse]):
    """Client for the ``/dataverses`` endpoints.

    ``id`` is the alias (``harvard``, ``SEE_Precursors``), the database
    id, or the special ``:root`` spelling the API documents for the root
    collection; a collection URL works too.
    """

    path = "dataverses"
    model = Dataverse
    batch_size = 0

    search = unsupported_operation("search", use="client.search.search()")
    iterate = unsupported_operation("iterate", use="client.search.iterate()")
    collect = unsupported_operation("collect", use="client.search.collect()")
    first = unsupported_operation("first", use="client.search.first()")
    count = unsupported_operation("count", use="client.search.count()")

    @override
    def _normalize_id(self, value: str) -> str:
        """Return the bare alias or database id behind ``value``."""
        return normalize_dataverse_alias(value)

    @override
    def _item_path(self, id: str | int) -> str:
        """Build the item path, preserving ``:`` for ``:root``."""
        return f"{self.path}/{quote(self._normalize_id(str(id)), safe=':')}"

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence | None = None,
        params: Mapping[str, Any] | None = None,
        return_owners: bool | None = None,
        return_child_count: bool | None = None,
    ) -> Dataverse:
        """Fetch one Dataverse collection.

        Published collections answer without credentials; unpublished
        ones need a token with access. ``return_owners`` includes the
        collections this one is part of, and ``return_child_count`` the
        direct child counts.

        Raises:
            ConfigurationError: ``select`` is passed; the route has no
                field selection.
        """
        if select is not None:
            raise ConfigurationError(
                f"{type(self).__name__} does not support field selection."
            )
        merged: dict[str, Any] = dict(params) if params else {}
        if return_owners is not None:
            merged["returnOwners"] = "true" if return_owners else "false"
        if return_child_count is not None:
            merged["returnChildCount"] = "true" if return_child_count else "false"
        response = await self._client.request(
            "GET", self._item_path(id), params=merged or None
        )
        body = self._client._parse_body(response)
        if not isinstance(body, dict):
            raise APIError(
                f"The collection route answered {type(body).__name__} "
                "instead of a JSON object.",
                request=attached_request(response),
                response=response,
            )
        data = self._client._unwrapper.item(body)
        return self._validate(
            data, request=attached_request(response), response=response
        )

    async def contents(self, id: str | int) -> list[DataverseContent]:
        """List the direct children of one Dataverse collection.

        The route answers one list with the child collections first and
        the child datasets second, each ordered by database id; it does
        not page and does not recurse into child collections. A large
        collection (the root of a busy installation, for example) can
        make this route slow.
        """
        response = await self._client.request(
            "GET", f"{self.path}/{self._normalize_id(str(id))}/contents"
        )
        body = self._client._parse_body(response)
        request = attached_request(response)
        return [
            validate_model(DataverseContent, entry, request=request, response=response)
            for entry in self._client._unwrapper.results(body)
        ]

    async def facets(self, id: str | int) -> list[str]:
        """Return the facet field names of one Dataverse collection."""
        response = await self._client.request(
            "GET", f"{self.path}/{self._normalize_id(str(id))}/facets"
        )
        body = self._client._parse_body(response)
        return [str(entry) for entry in self._client._unwrapper.results(body)]

    async def facet_details(self, id: str | int) -> list[Facet]:
        """Return the facets of one Dataverse collection with their details.

        Sends ``returnDetails=true``, so every facet carries its display
        name and database id.
        """
        response = await self._client.request(
            "GET",
            f"{self.path}/{self._normalize_id(str(id))}/facets",
            params={"returnDetails": "true"},
        )
        body = self._client._parse_body(response)
        request = attached_request(response)
        return [
            validate_model(Facet, entry, request=request, response=response)
            for entry in self._client._unwrapper.results(body)
        ]


__all__ = ["DataversesResource"]
