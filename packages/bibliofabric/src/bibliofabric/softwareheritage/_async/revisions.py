"""Client for the revision routes of the archive API."""

from typing import Any, override
from urllib.parse import quote

from bibliofabric import unsupported_operation
from bibliofabric.exceptions import ConfigurationError

from ..ids import object_hash
from ..models import DirectoryEntry, Revision, RevisionDirectory
from .resources import SoftwareHeritageResource

_LOG_MAX_LIMIT = 1000


class RevisionsResource(SoftwareHeritageResource[Revision]):
    """Client for the ``/revision/`` routes: revisions, their log, and root directory."""

    path = "revision"
    model = Revision
    batch_size = 0

    @override
    def _item_path(self, id: str | int) -> str:
        """Return the revision path for a SWHID or a raw sha1_git."""
        return f"revision/{object_hash(str(id))}/"

    async def log(
        self,
        id: str | int,
        *,
        limit: int | None = None,
    ) -> list[Revision]:
        """Return the commit log heading to a revision.

        The route serves one array in BFS order; ``limit`` bounds the BFS
        traversal (upstream default 10, capped at 1000). The route sends no
        ``Link`` header, so long logs need one call per starting revision.
        """
        if limit is not None and not 0 < limit <= _LOG_MAX_LIMIT:
            raise ConfigurationError(
                f"limit must be between 1 and {_LOG_MAX_LIMIT}, got {limit}."
            )
        params = {"limit": limit} if limit is not None else None
        return await self._get_list(
            f"{self._item_path(id)}log/", Revision, params=params
        )

    async def directory(self, id: str | int) -> RevisionDirectory:
        """Return the root directory entries of a revision."""
        return await self._get_one(
            f"{self._item_path(id)}directory/", RevisionDirectory
        )

    async def directory_entry(self, id: str | int, path: str) -> DirectoryEntry:
        """Return the entry a relative ``path`` points to under the root directory.

        A file path answers with the content metadata of the file (checksums
        and length); a directory path answers with its entry object.
        """
        stripped = path.strip().strip("/")
        if not stripped:
            raise ConfigurationError("path must be a non-empty relative path.")
        quoted = quote(stripped, safe="/")
        return await self._get_one(
            f"{self._item_path(id)}directory/{quoted}/", DirectoryEntry
        )

    async def vulnerabilities(self, id: str | int) -> list[dict[str, Any]]:
        """Return the known vulnerabilities affecting a revision.

        Most revisions answer ``404``; the route exists for revisions that a
        vulnerability report covers, and each answer item keeps the raw
        advisory shape.
        """
        response = await self._client.request(
            "GET", f"{self._item_path(id)}vulnerabilities/"
        )
        body = self._client._parse_body(response)
        with self._unwrap_context(response):
            if not isinstance(body, list):
                raise ConfigurationError(
                    f"Revision vulnerabilities expected a list answer, got "
                    f"{type(body).__name__}."
                )
            return body

    search = unsupported_operation("search", use="log() for the commit history")
    iterate = unsupported_operation("iterate", use="log() for the commit history")
    collect = unsupported_operation("collect", use="log() for the commit history")
    count = unsupported_operation("count")
    batch_get = unsupported_operation("batch_get", use="get() per revision")


__all__ = ["RevisionsResource"]
