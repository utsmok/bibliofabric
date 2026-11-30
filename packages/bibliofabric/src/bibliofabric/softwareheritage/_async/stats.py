"""Client for the archive statistics and health routes."""

from typing import Any

from bibliofabric import unsupported_operation

from ..models import ArchiveStats
from .resources import SoftwareHeritageResource


class StatsResource(SoftwareHeritageResource[ArchiveStats]):
    """Client for the ``/stat/counters/`` route."""

    path = "stat/counters"
    model = ArchiveStats
    batch_size = 0

    async def get(
        self, id: str | int = "", *, select: Any = None, params: Any = None
    ) -> ArchiveStats:
        """Return the archive-wide counters (contents, origins, and more)."""
        del id, select, params
        return await self._get_one("stat/counters/", ArchiveStats)

    search = unsupported_operation("search")
    iterate = unsupported_operation("iterate")
    collect = unsupported_operation("collect")
    count = unsupported_operation("count")
    batch_get = unsupported_operation("batch_get")


__all__ = ["StatsResource"]
