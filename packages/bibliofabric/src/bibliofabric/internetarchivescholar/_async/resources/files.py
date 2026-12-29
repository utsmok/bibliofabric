"""Client for the file routes: lookup by checksum, get, and the releases sharing a file."""

from collections.abc import Mapping
from typing import Any

from bibliofabric import OnError, Page
from bibliofabric.exceptions import ValidationError

from ...dialect import API_PATH, FILE_ID_TYPES
from ...models import File, Release
from .base import InternetArchiveScholarResource, _ListResource


class _FileReleases(_ListResource[Release]):
    """The releases that share one file; the path is bound per call."""

    path = f"{API_PATH}/file"
    model = Release


class FilesResource(InternetArchiveScholarResource[File]):
    """Client for the ``/file`` routes of the catalog.

    ``lookup`` finds a file by ``sha1``, ``sha256``, ``md5``, or
    ``legacy_ident``. The routes that add a URL to a file need an API
    key and are not part of this client.
    """

    path = f"{API_PATH}/file"
    model = File
    lookup_id_types = FILE_ID_TYPES

    async def releases(
        self,
        id: str,
        *,
        page: int | None = None,
        page_size: int | None = None,
        show_hidden: bool = False,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[Release]:
        """Return one page of the releases that share a file."""
        return await self._page(
            _FileReleases(self._client, path=f"{self._item_path(id)}/releases"),
            page=page,
            page_size=page_size,
            show_hidden=show_hidden,
            on_error=on_error,
            failures=failures,
            params=params,
        )


__all__ = ["FilesResource"]
