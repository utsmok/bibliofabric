"""Client for the NASA ADS libraries (biblib) read endpoints.

The libraries service stores the private and public bibcode collections ADS
users build in the interface. This resource wraps the three read routes:
``GET /biblib/libraries`` lists the caller's libraries, ``GET
/biblib/libraries/{library_id}`` returns one library with its documents
(paged by ``start`` and ``rows``), and the same route serves public
libraries to any authenticated user. Creating, editing, and deleting
libraries and documents are write routes and stay unwrapped.

Sources: the ``Libraries_API_Python`` notebook and the ``biblib.yaml``
OpenAPI service in the ``adsabs-dev-api`` repository; the ``biblib-service``
source confirms that a public library is read through the same
``libraries/{library_id}`` route.
"""

from collections.abc import Mapping, Sequence
from typing import Any, Literal, override
from urllib.parse import quote

from bibliofabric import ConfigurationError, attached_request, unsupported_operation
from bibliofabric.exceptions import validate_model

from ..dialect import NASADS_DIALECT
from ..models import LibraryContents, LibraryList
from .resources import NasAdsResource

LibrarySort = Literal["date_created", "date_last_modified", "name"]
"""A sort key of the list-libraries route."""

LibraryOrder = Literal["asc", "desc"]
"""The sort direction of the list-libraries route."""

LibraryAccessType = Literal["all", "owner", "collaborator"]
"""A filter for the libraries listed: every one, owned, or shared."""


def _library_id(id: str | int) -> str:
    """Normalize and URL-encode one library id."""
    normalized = str(id).strip()
    if not normalized:
        raise ConfigurationError("The library id must be a non-empty string.")
    return quote(normalized, safe="")


class LibrariesResource(NasAdsResource[LibraryContents]):
    """Client for the ``biblib/libraries`` read endpoints."""

    path = "biblib/libraries"
    model = LibraryContents
    dialect = NASADS_DIALECT

    search = unsupported_operation("search", use="list()")
    iterate = unsupported_operation("iterate", use="list()")
    count = unsupported_operation("count", use="list()")
    collect = unsupported_operation("collect", use="list()")
    first = unsupported_operation("first", use="list()")
    batch_get = unsupported_operation("batch_get", use="list()")
    exists = unsupported_operation("exists", use="get()")

    async def list(
        self,
        *,
        start: int = 0,
        rows: int | None = None,
        sort: LibrarySort | None = None,
        order: LibraryOrder | None = None,
        access_type: LibraryAccessType | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> LibraryList:
        """List the libraries of the token's user through ``GET /libraries``.

        ``start`` and ``rows`` page the list; ``sort`` and ``order`` order it
        (the service defaults to ``date_created`` ascending).
        """
        query_params: dict[str, Any] = {"start": start}
        if rows is not None:
            query_params["rows"] = rows
        if sort is not None:
            query_params["sort"] = sort
        if order is not None:
            query_params["order"] = order
        if access_type is not None:
            query_params["access_type"] = access_type
        response = await self._client.request(
            "GET",
            self.path,
            params={**query_params, **(params or {})},
        )
        parsed = self._client._parse_body(response)
        return validate_model(
            LibraryList,
            parsed,
            request=attached_request(response),
            response=response,
        )

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        start: int = 0,
        rows: int | None = None,
        sort: str | None = None,
        raw: bool | None = None,
        notes: bool | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> LibraryContents:
        """Read one library with its documents through ``GET /libraries/{id}``.

        Any authenticated user can read a library whose ``public`` flag is
        true through this route. The route also validates the stored bibcodes
        against Solr: ``documents`` carries the bibcodes of the requested
        page, and ``updates`` summarizes what the validation changed.

        ``start`` and ``rows`` page the documents, ``sort`` orders them (the
        service default is ``date desc``), and ``select`` names the fields
        the Solr validation returns (comma-joined, default ``bibcode``).
        ``raw=True`` returns the stored bibcodes even when ADS no longer
        holds them, and ``notes=True`` attaches the library's notes.
        """
        query_params: dict[str, Any] = {"start": start}
        if rows is not None:
            query_params["rows"] = rows
        if sort is not None:
            query_params["sort"] = sort
        if raw is not None:
            query_params["raw"] = raw
        if notes is not None:
            query_params["notes"] = notes
        if select is not None:
            query_params["fl"] = ",".join(select)
        if params is not None:
            query_params.update(params)
        response = await self._client.request(
            "GET",
            f"{self.path}/{_library_id(id)}",
            params=query_params or None,
        )
        parsed = self._client._parse_body(response)
        return validate_model(
            LibraryContents,
            parsed,
            request=attached_request(response),
            response=response,
        )


__all__ = [
    "LibraryAccessType",
    "LibrariesResource",
    "LibraryOrder",
    "LibrarySort",
]
