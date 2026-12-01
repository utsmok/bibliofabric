"""Client for the Dryad version endpoints."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any, override

from bibliofabric import OnError, attached_request, unsupported_operation
from bibliofabric._async.resources import _check_on_error
from bibliofabric.exceptions import APIError, ConfigurationError, ValidationError
from bibliofabric.paging import Page

from ..models import DryadFile, DryadVersion
from .resources import DryadResource


class VersionsResource(DryadResource[DryadVersion]):
    """Client for the ``/versions`` endpoints.

    Version ids are the integers in ``_links.self.href`` of a version
    record; :meth:`bibliofabric.dryad.DatasetsResource.versions` hands
    them out.
    """

    path = "versions"
    model = DryadVersion
    batch_size = 0

    search = unsupported_operation("search", use="client.datasets.versions(doi)")
    iterate = unsupported_operation("iterate", use="client.datasets.versions(doi)")
    collect = unsupported_operation("collect", use="client.datasets.versions(doi)")
    first = unsupported_operation("first", use="client.datasets.versions(doi)")
    count = unsupported_operation("count", use="client.datasets.versions(doi)")

    @override
    def _normalize_id(self, value: str) -> str:
        """Return the bare numeric version id."""
        text = value.strip()
        if not text.isdigit():
            raise ConfigurationError(
                f"{value!r} is not a Dryad version id (expected digits)."
            )
        return text

    async def files(
        self,
        id: str | int,
        *,
        page: int | None = None,
        page_size: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[DryadFile]:
        """List the files of one version, with path, size, and checksums."""
        _check_on_error(on_error)
        query_params = self._search_params(
            filters=None, page=page, page_size=page_size, params=params
        )
        response = await self._client.request(
            "GET",
            f"{self.path.rstrip('/')}/{self._normalize_id(str(id))}/files",
            params=query_params,
        )
        body = self._client._parse_body(response)
        if not isinstance(body, dict):
            raise APIError(
                f"The files route answered {type(body).__name__} instead "
                "of a JSON object.",
                request=attached_request(response),
                response=response,
            )
        return self._page_of(
            body,
            DryadFile,
            page=page,
            on_error=on_error,
            failures=failures,
            response=response,
        )

    async def download(self, id: str | int, dest: Path | str) -> Path:
        """Stream one version as a zip to ``dest`` and return the path.

        Like the dataset download, the route requires a bearer token;
        without credentials the API answers 401 and the client raises.
        """
        return await self._client.download(
            f"{self.path.rstrip('/')}/{self._normalize_id(str(id))}/download",
            dest,
            headers={"Accept": "application/zip"},
        )


__all__ = ["VersionsResource"]
