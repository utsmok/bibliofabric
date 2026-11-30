"""Client for the Dryad dataset endpoints: browse, search, versions, downloads."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any, override

from pydantic import BaseModel

from bibliofabric import OnError
from bibliofabric._async.resources import _check_on_error
from bibliofabric.exceptions import ValidationError
from bibliofabric.paging import Page

from ..ids import normalize_dryad_doi
from ..models import DryadDataset, DryadVersion
from .resources import DryadResource


class DatasetsResource(DryadResource[DryadDataset]):
    """Client for the ``/datasets`` and ``/search`` endpoints.

    ``get`` and :meth:`versions` take any Dryad DOI spelling; the DOI
    travels URL-encoded (``doi%3A10.5061%2Fdryad.<suffix>``), as the API
    requires. ``search``/``iterate``/``collect``/``first``/``count`` hit
    the ``/search`` route with its filter set (:class:`bibliofabric.dryad.
    DryadSearchFilters`); :meth:`browse` pages through the plain
    ``/datasets`` route with its smaller filter set
    (:class:`bibliofabric.dryad.DryadBrowseFilters`). There is no sort,
    cursor, or field-selection parameter on either route.
    """

    path = "datasets"
    model = DryadDataset
    batch_size = 0

    @override
    def _normalize_id(self, value: str) -> str:
        """Return the ``doi:10.5061/dryad.<suffix>`` spelling."""
        return normalize_dryad_doi(value)

    @override
    def _search_path(self, query: str | None) -> str:
        """Route every free-text search to the ``/search`` engine."""
        return "search"

    def _encoded(self, id: str) -> str:
        """Return the URL-encoded DOI for a sub-route path."""
        return self._item_path(id).split("/", 1)[1]

    async def browse(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        page: int | None = None,
        page_size: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[DryadDataset]:
        """Page through every public dataset, newest first.

        This is the plain ``GET /datasets`` browse route. ``filters`` takes
        a :class:`bibliofabric.dryad.DryadBrowseFilters` (journal ISSN,
        journal name, manuscript number, curation status) or a mapping.
        For free-text and filtered queries use :meth:`search`.
        """
        _check_on_error(on_error)
        query_params = self._search_params(
            filters=filters,
            page=page,
            page_size=page_size,
            params=params,
        )
        response = await self._client.request("GET", self.path, params=query_params)
        body = self._client._parse_body(response)
        return self._page_of(
            body,
            DryadDataset,
            page=page,
            on_error=on_error,
            failures=failures,
            response=response,
        )

    async def versions(
        self,
        id: str,
        *,
        page: int | None = None,
        page_size: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[DryadVersion]:
        """List the versions of one dataset, oldest first.

        ``id`` is any Dryad DOI spelling; the dataset DOI addresses the
        whole version family. The list starts at version 1.
        """
        _check_on_error(on_error)
        query_params = self._search_params(
            filters=None, page=page, page_size=page_size, params=params
        )
        response = await self._client.request(
            "GET",
            f"{self.path.rstrip('/')}/{self._encoded(id)}/versions",
            params=query_params,
        )
        body = self._client._parse_body(response)
        return self._page_of(
            body,
            DryadVersion,
            page=page,
            on_error=on_error,
            failures=failures,
            response=response,
        )

    async def download(self, id: str, dest: Path | str) -> Path:
        """Stream the latest version of the dataset as a zip to ``dest``.

        Returns the path. The route requires a bearer token: without
        ``client_id`` and ``client_secret`` set, the API answers 401 and
        the client raises. The package holds all files of the version plus
        its ``metadata.xml``.
        """
        return await self._client.download(
            f"{self.path.rstrip('/')}/{self._encoded(id)}/download",
            dest,
            headers={"Accept": "application/zip"},
        )


__all__ = ["DatasetsResource"]
