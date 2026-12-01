"""Client for the SWHID resolve and raw-object routes."""

from pathlib import Path

from bibliofabric import unsupported_operation

from ..ids import swhid_path
from ..models import ResolvedSwhid
from .resources import SoftwareHeritageResource


class ResolveResource(SoftwareHeritageResource[ResolvedSwhid]):
    """Client for the ``/resolve/`` route."""

    path = "resolve"
    model = ResolvedSwhid
    batch_size = 0

    def _item_path(self, id: str | int) -> str:
        """Return the resolve path for a SWHID."""
        return f"resolve/{swhid_path(str(id))}/"

    search = unsupported_operation("search")
    iterate = unsupported_operation("iterate")
    collect = unsupported_operation("collect")
    count = unsupported_operation("count")
    batch_get = unsupported_operation("batch_get", use="get() per SWHID")


class RawResource(SoftwareHeritageResource[ResolvedSwhid]):
    """Client for the ``/raw/`` route.

    The route serves the internal representation of an archive object as an
    octet stream, so its only operation is a download to a path.
    """

    path = "raw"
    model = ResolvedSwhid
    batch_size = 0

    async def download(self, swhid: str, dest: Path | str) -> Path:
        """Download the raw object bytes of a SWHID to ``dest``."""
        return await self._client.download(
            f"raw/{swhid_path(swhid)}/", dest, headers={"Accept": "*/*"}
        )

    get = unsupported_operation("get", use="download() for the raw bytes")
    search = unsupported_operation("search")
    iterate = unsupported_operation("iterate")
    collect = unsupported_operation("collect")
    count = unsupported_operation("count")
    batch_get = unsupported_operation("batch_get")


__all__ = ["RawResource", "ResolveResource"]
