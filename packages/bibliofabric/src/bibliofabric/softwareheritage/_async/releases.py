"""Client for the release route of the archive API."""

from bibliofabric import unsupported_operation

from ..ids import object_hash
from ..models import Release
from .resources import SoftwareHeritageResource


class ReleasesResource(SoftwareHeritageResource[Release]):
    """Client for the ``/release/`` route."""

    path = "release"
    model = Release
    batch_size = 0

    def _item_path(self, id: str | int) -> str:
        """Return the release path for a SWHID or a raw sha1_git."""
        return f"release/{object_hash(str(id))}/"

    search = unsupported_operation("search")
    iterate = unsupported_operation("iterate")
    collect = unsupported_operation("collect")
    count = unsupported_operation("count")
    batch_get = unsupported_operation("batch_get", use="get() per release")


__all__ = ["ReleasesResource"]
