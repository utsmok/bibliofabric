"""Client for the Dataverse file endpoints."""

from collections.abc import Mapping, Sequence
from typing import Any, override

from bibliofabric import attached_request, unsupported_operation
from bibliofabric.exceptions import APIError, ConfigurationError, NotFoundError

from ..ids import normalize_file_id
from ..models import FileMetadata
from .resources import DataverseResource, identifier_route


class FilesResource(DataverseResource[FileMetadata]):
    """Client for the ``/files`` endpoints.

    ``get`` accepts the numeric file id (``2498426``) or the file
    persistent id (``doi:10.7910/DVN/27221/MFKS54``). The route answers
    the same file metadata entry the version file lists carry.
    """

    path = "files"
    model = FileMetadata
    batch_size = 0

    search = unsupported_operation("search", use="client.search.search()")
    iterate = unsupported_operation("iterate", use="client.search.iterate()")
    collect = unsupported_operation("collect", use="client.search.collect()")
    first = unsupported_operation("first", use="client.search.first()")
    count = unsupported_operation("count", use="client.search.count()")

    @override
    def _normalize_id(self, value: str) -> str:
        """Return the bare numeric file id behind ``value``."""
        return normalize_file_id(value)

    @override
    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when the file exists, ``False`` on 404."""
        segment, query = identifier_route(id)
        try:
            await self._client.request("GET", f"files/{segment}", params=query or None)
        except NotFoundError:
            return False
        return True

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> FileMetadata:
        """Fetch one file's metadata entry.

        A persistent id rides the ``files/:persistentId`` route; a
        numeric id the plain ``files/{id}`` route. The answer carries the
        ``dataFile`` object with the checksum, content type, and size,
        nested in the version file metadata.

        Raises:
            ConfigurationError: ``select`` is passed; the route has no
                field selection.
        """
        if select is not None:
            raise ConfigurationError(
                f"{type(self).__name__} does not support field selection."
            )
        segment, query = identifier_route(id)
        merged: dict[str, Any] = {**query, **(dict(params) if params else {})}
        response = await self._client.request(
            "GET", f"files/{segment}", params=merged or None
        )
        body = self._client._parse_body(response)
        if not isinstance(body, dict):
            raise APIError(
                f"The file route answered {type(body).__name__} instead of "
                "a JSON object.",
                request=attached_request(response),
                response=response,
            )
        data = self._client._unwrapper.item(body)
        return self._validate(
            data, request=attached_request(response), response=response
        )


__all__ = ["FilesResource"]
