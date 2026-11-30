"""Client for the directory routes of the archive API."""

from typing import override
from urllib.parse import quote

from bibliofabric import unsupported_operation
from bibliofabric.exceptions import ConfigurationError

from ..ids import object_hash
from ..models import DirectoryEntry
from .resources import SoftwareHeritageResource


class DirectoriesResource(SoftwareHeritageResource[DirectoryEntry]):
    """Client for the ``/directory/`` routes.

    The route answers a directory as the array of its entries, and a
    directory plus path as the single entry the path resolves to.
    """

    path = "directory"
    model = DirectoryEntry
    batch_size = 0

    @override
    def _item_path(self, id: str | int) -> str:
        """Return the directory path for a SWHID or a raw sha1_git."""
        return f"directory/{object_hash(str(id))}/"

    async def entries(self, id: str | int) -> list[DirectoryEntry]:
        """Return the entries of a directory."""
        return await self._get_list(self._item_path(id), DirectoryEntry)

    async def entry(self, id: str | int, path: str) -> DirectoryEntry:
        """Return the entry a relative ``path`` resolves to under a directory.

        A file path answers with the content metadata of the file (checksums
        and length); a directory path answers with its entry object.
        """
        stripped = path.strip().strip("/")
        if not stripped:
            raise ConfigurationError("path must be a non-empty relative path.")
        return await self._get_one(
            f"{self._item_path(id)}{quote(stripped, safe='/')}/", DirectoryEntry
        )

    get = unsupported_operation("get", use="entries() for the entry list")
    search = unsupported_operation("search")
    iterate = unsupported_operation("iterate")
    collect = unsupported_operation("collect")
    count = unsupported_operation("count")
    batch_get = unsupported_operation("batch_get", use="entries() per directory")


__all__ = ["DirectoriesResource"]
