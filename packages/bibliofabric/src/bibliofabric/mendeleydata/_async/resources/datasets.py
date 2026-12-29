"""Client for the dataset routes of the Mendeley Data public API."""

from collections.abc import AsyncIterator, Mapping, Sequence
from pathlib import Path
from typing import Any, override
from urllib.parse import quote

import httpx

from bibliofabric import attached_request, unsupported_operation, validate_model
from bibliofabric.exceptions import APIError, ConfigurationError, NotFoundError

from ...dialect import ROOT_FOLDER_ID
from ...ids import normalize_dataset_id, normalize_mendeley_data_doi
from ...models import (
    MendeleyDataDataset,
    MendeleyDataFile,
    MendeleyDataFolder,
    MendeleyDataSnapshot,
    MendeleyDataVersion,
)
from .base import _OAI_USE, MendeleyDataResource


def _version_params(version: int | None) -> dict[str, Any]:
    """Return the query that selects a version, or an empty mapping."""
    return {} if version is None else {"version": version}


class DatasetsResource(MendeleyDataResource[MendeleyDataDataset]):
    """Client for the ``/datasets/{id}`` routes.

    ``get`` takes a bare dataset id or a dataset page URL and ``get_by_doi``
    both DOI forms. Every other method takes the dataset id first, as the
    routes do. ``batch_get`` sends one ``GET`` per id, because the API has
    no route that answers several datasets at once; the public API has no
    list or search route, so the generic list operations raise.
    """

    path = "datasets"
    model = MendeleyDataDataset
    batch_size = 1

    search = unsupported_operation("search", use=_OAI_USE)
    iterate = unsupported_operation("iterate", use=_OAI_USE)
    collect = unsupported_operation("collect", use=_OAI_USE)
    first = unsupported_operation("first", use=_OAI_USE)
    count = unsupported_operation("count", use=_OAI_USE)

    @override
    def _normalize_id(self, value: str) -> str:
        """Return the bare lowercase dataset id (a dataset page URL also parses)."""
        return normalize_dataset_id(value)

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
        version: int | None = None,
    ) -> MendeleyDataDataset:
        """Fetch one dataset; an unknown id or version raises :class:`NotFoundError`.

        ``id`` is the bare dataset id or a dataset page URL without a
        version. ``version`` selects one published version; without it the
        latest version answers, with its files across every folder.
        """
        self._check_version(version)
        query_params: dict[str, Any] = {**_version_params(version)}
        if params is not None:
            query_params.update(params)
        return await super().get(id, select=select, params=query_params or None)

    async def get_by_doi(self, doi: str) -> MendeleyDataDataset:
        """Fetch the dataset behind a Mendeley Data DOI.

        ``doi`` is ``10.17632/<id>`` (the latest version answers) or
        ``10.17632/<id>.<version>`` (that version answers); the ``doi:``
        spelling, a doi.org URL, and a dataset page URL with a version
        parse as well. The routes take the bare id, so the client splits
        the DOI into the dataset id and the version before the request.
        """
        parsed = normalize_mendeley_data_doi(doi)
        return await self.get(parsed.dataset_id, version=parsed.version)

    async def versions(self, id: str) -> list[MendeleyDataVersion]:
        """List every published version of a dataset, oldest first."""
        response = await self._client.request("GET", f"{self._item_path(id)}/versions")
        return self._list_of(
            self._client._parse_body(response), MendeleyDataVersion, response=response
        )

    async def snapshot(
        self, id: str, *, version: int | None = None
    ) -> MendeleyDataSnapshot:
        """Fetch the registered metadata of one version (``GET .../snapshot``).

        The snapshot is the record Mendeley Data registers with DataCite;
        its field names differ from the dataset record. Without ``version``
        the latest version answers.
        """
        self._check_version(version)
        path = f"{self._item_path(id)}/snapshot"
        if version is not None:
            path = f"{path}/{version}"
        response = await self._client.request("GET", path)
        return validate_model(
            MendeleyDataSnapshot,
            self._client._unwrapper.item(self._client._parse_body(response)),
            request=attached_request(response),
            response=response,
        )

    async def files(
        self, id: str, *, folder_id: str, version: int
    ) -> list[MendeleyDataFile]:
        """List the files of one folder of one version.

        ``folder_id`` is a folder id from :meth:`folders` or ``"root"`` for
        the files outside every folder. Both parameters are required
        upstream: without them the API answers HTTP 200 with
        ``{"error": 400}``, which the client raises as
        :class:`~bibliofabric.exceptions.ConfigurationError`. An unknown
        folder raises the same error; an unknown version raises
        :class:`NotFoundError`. The route ignores its ``$limit`` parameter
        and answers the whole folder in one response.
        """
        self._check_version(version)
        if not folder_id.strip():
            raise ConfigurationError(
                "folder_id must be a non-empty folder id or 'root'."
            )
        response = await self._client.request(
            "GET",
            f"{self._item_path(id)}/files",
            params={"folder_id": folder_id, "version": version},
        )
        return self._list_of(
            self._client._parse_body(response), MendeleyDataFile, response=response
        )

    async def iter_files(
        self, id: str, *, version: int
    ) -> AsyncIterator[MendeleyDataFile]:
        """Yield every file of one version: the root folder first, then each folder.

        One version holds its files in a tree of folders and the API lists
        one folder per request, so this walks the root folder and then every
        folder of :meth:`folders`.
        """
        for file in await self.files(id, folder_id=ROOT_FOLDER_ID, version=version):
            yield file
        for folder in await self.folders(id, version):
            folder_id = folder.id
            if folder_id is None:
                continue
            for file in await self.files(id, folder_id=folder_id, version=version):
                yield file

    async def folders(self, id: str, version: int) -> list[MendeleyDataFolder]:
        """List the folders of one version, each with its ``parent_id``."""
        self._check_version(version)
        response = await self._client.request(
            "GET", f"{self._item_path(id)}/folders/{version}"
        )
        return self._list_of(
            self._client._parse_body(response), MendeleyDataFolder, response=response
        )

    async def file(
        self, id: str, file_id: str, *, version: int | None = None
    ) -> MendeleyDataFile:
        """Fetch one file's metadata (``GET .../files/{file_id}``).

        An unknown file raises :class:`NotFoundError`.
        """
        self._check_version(version)
        response = await self._client.request(
            "GET",
            f"{self._item_path(id)}/files/{self._file_segment(file_id)}",
            params=_version_params(version),
        )
        return validate_model(
            MendeleyDataFile,
            self._client._unwrapper.item(self._client._parse_body(response)),
            request=attached_request(response),
            response=response,
        )

    async def file_url(
        self,
        id: str,
        file_id: str,
        *,
        version: int | None = None,
        viewed: bool = False,
    ) -> str:
        """Return the storage URL that serves one file.

        The route answers HTTP 200 with ``{"status": "OK", "url": ...}`` and
        the URL of the object in the public file bucket. ``viewed=True``
        asks for the view route (``file_viewed``) instead of the download
        route (``file_downloaded``); on 2026-12-29 both answered the same
        URL.
        """
        event = "file_viewed" if viewed else "file_downloaded"
        response = await self._client.request(
            "GET",
            f"{self._item_path(id)}/files/{self._file_segment(file_id)}/{event}",
            params=_version_params(version),
        )
        body = self._client._parse_body(response)
        url = body.get("url") if isinstance(body, dict) else None
        if not isinstance(url, str) or not url:
            raise APIError(
                "The file URL route of Mendeley Data answered no url.",
                body=body,
                response=response,
                redacted_query_params=self._client._redacted_query_params,
            )
        return url

    async def download_file(
        self,
        id: str,
        file_id: str,
        dest: Path | str,
        *,
        version: int | None = None,
    ) -> Path:
        """Stream one file to ``dest`` and return the path.

        Asks :meth:`file_url` for the storage URL and streams the object
        from there; the body lands in a temporary file next to ``dest`` and
        replaces ``dest`` once complete.
        """
        url = await self.file_url(id, file_id, version=version)
        return await self._client.download(url, dest)

    @override
    async def _fetch_batch_chunk(
        self,
        field: str,
        chunk: list[str],
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> tuple[list[dict[str, Any]], httpx.Response]:
        """Fetch the one dataset of a chunk with ``GET``.

        ``batch_size`` is 1, so a chunk holds one id. An unknown id answers
        an empty record list, which leaves it out of the ``batch_get``
        result.
        """
        del field  # records are keyed by ``id``; a chunk holds one dataset
        self._check_no_select(select)
        try:
            response = await self._client.request(
                "GET", self._item_path(chunk[0]), params=params
            )
        except NotFoundError as error:
            if error.response is None:
                raise
            return [], error.response
        return [
            self._client._unwrapper.item(self._client._parse_body(response))
        ], response

    @staticmethod
    def _file_segment(file_id: str) -> str:
        """Return the URL-encoded file id, or raise on an empty one."""
        text = file_id.strip()
        if not text:
            raise ConfigurationError("file_id must be a non-empty file id.")
        return quote(text, safe="")


__all__ = ["DatasetsResource"]
