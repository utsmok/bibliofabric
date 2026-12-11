"""Client for the NSF award export files.

NSF publishes one zipped JSON export per fiscal year on the award search
site. The ``s3/list-files`` route names the files and carries a presigned
download URL per file; the download itself streams from S3.
"""

from pathlib import Path

from bibliofabric import BaseApiClient, NotFoundError, attached_request, validate_model

from ..models import S3FileList

_LIST_FILES_PATH = "v2/s3/list-files"


class ExportsResource:
    """Client for the fiscal-year award export files."""

    def __init__(self, client: BaseApiClient) -> None:
        """Build the exports client over an owning :class:`NsfAwardsClient`."""
        self._client = client

    async def list_files(self) -> S3FileList:
        """List the export files with their sizes and download URLs.

        A historical year is a few kilobytes; a recent year is over
        150 MB. Check ``size`` before downloading.
        """
        response = await self._client.request("GET", _LIST_FILES_PATH)
        body = self._client._parse_body(response)
        return validate_model(
            S3FileList,
            body,
            request=attached_request(response),
            response=response,
        )

    async def download(self, file_name: str, dest: Path | str) -> Path:
        """Stream one export file from the listing to ``dest``.

        The presigned URL comes from the listing, so this method requests
        the listing first. An interrupted download leaves no partial file
        behind; the path is returned. Read the archive with
        :func:`bibliofabric.nsfawards.iter_export_awards`.
        """
        files = await self.list_files()
        download_url = next(
            (
                item.download_url
                for item in files.files
                if item.file_name == file_name and item.download_url
            ),
            None,
        )
        if download_url is None:
            names = ", ".join(item.file_name or "?" for item in files.files)
            raise NotFoundError(
                f"Export file {file_name!r} is not in the listing. Known files: {names}."
            )
        return await self._client.download(download_url, dest)


__all__ = ["ExportsResource"]
