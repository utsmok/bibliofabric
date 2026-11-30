"""Client for the Dataverse data access (download) endpoints."""

from collections.abc import Mapping
from pathlib import Path
from urllib.parse import urlencode

from bibliofabric import BaseApiClient
from bibliofabric.exceptions import ConfigurationError

from .resources import identifier_route


class AccessResource:
    """Client for the ``/access`` download endpoints.

    The routes stream the file bytes (the dataset bundle as one zip) and
    redirect to storage; the downloads go through the core atomic
    download, so an interrupted transfer leaves no partial file behind.
    A file whose access is restricted, or whose dataset requires a
    guestbook response, needs an API token on the client.
    """

    def __init__(self, client: BaseApiClient) -> None:
        self._client = client

    @staticmethod
    def _download_path(route: str, segment: str, query: Mapping[str, str]) -> str:
        """Join the route, path segment, and query into one download path."""
        text = f"{route}/{segment}"
        if query:
            text = f"{text}?{urlencode(query)}"
        return text

    @staticmethod
    def _validate_format(output_format: str | None) -> dict[str, str]:
        """Return the ``format`` query member for ``output_format``."""
        if output_format is None:
            return {}
        wanted = output_format.strip()
        if not wanted or "/" in wanted:
            raise ConfigurationError(
                f"{output_format!r} is not a Dataverse download format."
            )
        return {"format": wanted}

    async def datafile(
        self,
        id: str | int,
        dest: Path | str,
        *,
        output_format: str | None = None,
        image_thumb: str | None = None,
        no_var_header: bool | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> Path:
        """Download one data file to ``dest`` and return the path.

        ``id`` is the numeric file id or the file persistent id.
        ``output_format`` converts tabular files: ``original`` fetches
        the saved original (Stata, SPSS, ...), ``RData`` an R data frame,
        and ``prep`` pre-processed JSON. ``image_thumb`` renders image
        and PDF files as a thumbnail of the given pixel width
        (``"true"`` for the default 64). ``no_var_header`` drops the
        variable-name header line of tabular downloads. ``headers``
        carries raw HTTP headers, for example ``{"Range": "bytes=0-99"}``
        for a byte range.

        Raises:
            ConfigurationError: ``dest`` or ``output_format`` is empty or
                malformed.
        """
        if not str(dest).strip():
            raise ConfigurationError("dest must be a non-empty path.")
        segment, query = identifier_route(id)
        merged: dict[str, str] = {
            **query,
            **self._validate_format(output_format),
        }
        if image_thumb is not None:
            merged["imageThumb"] = image_thumb.strip()
        if no_var_header is not None:
            merged["noVarHeader"] = "true" if no_var_header else "false"
        return await self._client.download(
            self._download_path("access/datafile", segment, merged),
            dest,
            headers=headers,
        )

    async def dataset(
        self,
        id: str | int,
        dest: Path | str,
        *,
        output_format: str | None = None,
    ) -> Path:
        """Download the files of a dataset as one zip bundle to ``dest``.

        ``id`` is the numeric dataset id or the dataset persistent id.
        The bundle holds the files of the latest accessible version plus
        a ``MANIFEST.TXT``; tabular files ship in their archival form
        unless ``output_format="original"`` requests the saved originals.
        Files the caller cannot access (restricted, or over the
        installation's zip size limit) are missing from the bundle and
        named in the manifest. The download sends ``Accept:
        application/zip`` because the route rejects the client's JSON
        ``Accept`` header with 406.
        """
        if not str(dest).strip():
            raise ConfigurationError("dest must be a non-empty path.")
        segment, query = identifier_route(id)
        merged: dict[str, str] = {
            **query,
            **self._validate_format(output_format),
        }
        return await self._client.download(
            self._download_path("access/dataset", segment, merged),
            dest,
            headers={"Accept": "application/zip"},
        )


__all__ = ["AccessResource"]
