"""Client for the Dataverse info endpoints."""

from typing import TypeVar

from pydantic import BaseModel

from bibliofabric import BaseApiClient, attached_request, validate_model
from bibliofabric.exceptions import APIError

from ..models import (
    ExportFormats,
    MetadataBlockDefinition,
    MetadataBlockSummary,
    ServerInfo,
    ServerVersion,
)

_M = TypeVar("_M", bound=BaseModel)


class InfoResource:
    """Client for the ``/info`` endpoints.

    All three routes answer without credentials and name the
    installation the client points at, which matters because every
    Dataverse installation exposes the same API with its own
    configuration.
    """

    def __init__(self, client: BaseApiClient) -> None:
        self._client = client

    async def version(self) -> ServerVersion:
        """Return the Dataverse software version and build."""
        return await self._fetch("info/version", ServerVersion)

    async def server(self) -> ServerInfo:
        """Return the server name of the installation."""
        return await self._fetch("info/server", ServerInfo)

    async def export_formats(self) -> ExportFormats:
        """Return the dataset metadata exporters of the installation.

        The names are the ``exporter`` values the
        :meth:`DatasetsResource.export` route accepts (the ``Datacite``
        entry, for example, answers with the display name ``DataCite``).
        """
        return await self._fetch("info/exportFormats", ExportFormats)

    async def metadatablocks(self) -> list[MetadataBlockSummary]:
        """List the metadata blocks the installation defines."""
        response = await self._client.request("GET", "metadatablocks")
        body = self._client._parse_body(response)
        request = attached_request(response)
        return [
            validate_model(
                MetadataBlockSummary, entry, request=request, response=response
            )
            for entry in self._client._unwrapper.results(body)
        ]

    async def metadatablock(
        self, name: str, *, return_field_types: bool = True
    ) -> MetadataBlockDefinition:
        """Return the full definition of one metadata block.

        ``name`` is the block name (``citation`` and so on). Sends
        ``returnDatasetFieldTypes=true`` by default, so ``fields`` maps
        every field ``typeName`` to its definition.
        """
        params = {"returnDatasetFieldTypes": "true"} if return_field_types else None
        response = await self._client.request(
            "GET", f"metadatablocks/{name}", params=params
        )
        body = self._client._parse_body(response)
        request = attached_request(response)
        return validate_model(
            MetadataBlockDefinition,
            self._client._unwrapper.item(body),
            request=request,
            response=response,
        )

    async def _fetch(self, path: str, model: type[_M]) -> _M:
        """GET one info route and validate its ``data`` member as ``model``."""
        response = await self._client.request("GET", path)
        body = self._client._parse_body(response)
        if not isinstance(body, dict):
            raise APIError(
                f"The info route answered {type(body).__name__} instead of "
                "a JSON object.",
                request=attached_request(response),
                response=response,
            )
        data = self._client._unwrapper.item(body)
        return validate_model(
            model, data, request=attached_request(response), response=response
        )


__all__ = ["InfoResource"]
