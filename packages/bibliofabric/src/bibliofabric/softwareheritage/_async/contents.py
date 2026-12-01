"""Client for the content routes of the archive API."""

from pathlib import Path
from typing import override
from urllib.parse import quote

from bibliofabric import unsupported_operation
from bibliofabric.exceptions import ConfigurationError

from ..dialect import HASH_TYPES
from ..models import Content, Filetype, Language, License
from .resources import SoftwareHeritageResource

_SWHID_PARTS = 4


def _content_query(id: str) -> str:
    """Return a content lookup key quoted for the route path.

    The key is ``[hash_type:]hash`` with hash_type one of ``sha1``,
    ``sha1_git``, ``sha256``, or ``blake2s256``; a bare hash is a ``sha1``.
    """
    stripped = id.strip()
    if not stripped:
        raise ConfigurationError("The content id must be a non-empty string.")
    if stripped.startswith("swh:1:cnt:"):
        parts = stripped.split(";")[0].split(":")
        if len(parts) != _SWHID_PARTS or not parts[3]:
            raise ConfigurationError(
                f"Not a content SWHID: {stripped!r}. Expected swh:1:cnt:<hash>."
            )
        return f"sha1_git:{quote(parts[3], safe='')}"
    hash_type, _, hash_value = stripped.partition(":")
    if not hash_value:
        return quote(stripped, safe="")
    if hash_type not in HASH_TYPES:
        raise ConfigurationError(
            f"Unknown hash type {hash_type!r}; use one of "
            f"{', '.join(sorted(HASH_TYPES))} as hash_type:hash."
        )
    return f"{hash_type}:{quote(hash_value, safe='')}"


class ContentsResource(SoftwareHeritageResource[Content]):
    """Client for the ``/content/`` routes: blob metadata and derived facts."""

    path = "content"
    model = Content
    batch_size = 0

    @override
    def _item_path(self, id: str | int) -> str:
        """Return the content path for a ``[hash_type:]hash`` lookup key."""
        return f"content/{_content_query(str(id))}/"

    async def raw(self, id: str | int, dest: Path | str) -> Path:
        """Download the raw bytes of a content object to ``dest``.

        Returns the path the bytes landed on; an interrupted download leaves
        no partial file.
        """
        return await self._client.download(
            f"content/{_content_query(str(id))}/raw/",
            dest,
            headers={"Accept": "*/*"},
        )

    async def filetype(self, id: str | int) -> Filetype:
        """Return the detected MIME type of a content object."""
        return await self._get_one(
            f"content/{_content_query(str(id))}/filetype/", Filetype
        )

    async def language(self, id: str | int) -> Language:
        """Return the detected programming language of a content object."""
        return await self._get_one(
            f"content/{_content_query(str(id))}/language/", Language
        )

    async def license(self, id: str | int) -> License:
        """Return the detected license of a content object."""
        return await self._get_one(
            f"content/{_content_query(str(id))}/license/", License
        )

    search = unsupported_operation("search")
    iterate = unsupported_operation("iterate")
    collect = unsupported_operation("collect")
    count = unsupported_operation("count")
    batch_get = unsupported_operation("batch_get", use="get() per content")


__all__ = ["ContentsResource"]
