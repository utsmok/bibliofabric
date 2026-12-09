"""Client for the files of one OpenAPC release."""

from pathlib import Path

from bibliofabric.exceptions import ConfigurationError
from bibliofabric.zenodo import ZenodoClient

from ..archive import ReleaseArchive
from ..models import OpenapcRelease


class FilesResource:
    """Downloads and reads of one OpenAPC release's files.

    Every release so far carries the whole repository snapshot as one zip
    file; :meth:`download_archive` fetches it and :meth:`open_archive`
    opens it for the five harvest CSVs. A release with several files
    (none so far) is downloaded file by file with :meth:`download_file`.
    The requests go through the Zenodo records resource, so the download
    is streamed to disk and retried the way the Zenodo client retries.
    """

    def __init__(self, zenodo: ZenodoClient) -> None:
        self._records = zenodo.records

    async def download_archive(self, release: OpenapcRelease, dest: Path | str) -> Path:
        """Stream the release archive of ``release`` to ``dest``.

        The body goes to a temporary file next to ``dest`` and replaces it
        only when complete, so an interrupted download leaves no partial
        file behind. Parent directories are created, an existing file is
        overwritten, and the path is returned.

        Raises:
            ConfigurationError: the release record carries no single
                archive file; download its files individually with
                :meth:`download_file`.
        """
        if not release.file_key:
            raise ConfigurationError(
                f"Release {release.version or release.record_id} carries no "
                "single archive file; download its files individually with "
                "download_file()."
            )
        return await self.download_file(release, release.file_key, dest)

    async def download_file(
        self, release: OpenapcRelease, key: str, dest: Path | str
    ) -> Path:
        """Stream one file of ``release`` (``key`` from the file list) to ``dest``.

        Same atomic-write behaviour as :meth:`download_archive`.
        """
        return await self._records.download_file(release.record_id, key, dest)

    def open_archive(
        self, archive: Path | str, release: OpenapcRelease | None = None
    ) -> ReleaseArchive:
        """Open a downloaded release archive for the five harvest CSVs.

        Pass ``release`` so the archive carries the version that produced
        its bytes. The CSV layout is checked at open time; see
        :class:`bibliofabric.openapc.ReleaseArchive`.
        """
        return ReleaseArchive(archive, release=release)


__all__ = ["FilesResource"]
