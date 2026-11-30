"""Client for the Dataverse file endpoints."""

from collections.abc import Mapping, Sequence
from typing import Any, override

from bibliofabric import attached_request, validate_model
from bibliofabric.exceptions import APIError, ConfigurationError
from bibliofabric.paging import Page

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

    @override
    def _normalize_id(self, value: str) -> str:
        """Return the bare numeric file id behind ``value``."""
        return normalize_file_id(value)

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

    async def versions(
        self,
        id: str | int,
        *,
        page: int | None = None,
        page_size: int | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[FileMetadata]:
        """List the past versions of one file, paged.

        The route pages with ``limit`` and ``offset``; ``page`` is the
        zero-based offset index and ``page_size`` maps to ``limit``.
        ``params`` takes the route's switches verbatim, for example
        ``{"returnDatasetVersion": "true"}``.
        """
        segment, query = identifier_route(id)
        size = (
            self.dialect.default_page_size
            if page_size is None
            else min(page_size, self.dialect.max_page_size)
        )
        merged: dict[str, Any] = {
            **query,
            "limit": size,
            "offset": page if page is not None else 0,
            **(dict(params) if params else {}),
        }
        response = await self._client.request(
            "GET", f"files/{segment}/versions", params=merged
        )
        body = self._client._parse_body(response)
        request = attached_request(response)
        results = [
            validate_model(FileMetadata, entry, request=request, response=response)
            for entry in self._client._unwrapper.results(body)
        ]
        return Page(
            results=results,
            total=None,
            next_cursor=None,
            page=page if page is not None else 0,
            meta=self._client._unwrapper.meta(body),
        )


__all__ = ["FilesResource"]
