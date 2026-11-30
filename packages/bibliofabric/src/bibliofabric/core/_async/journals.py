"""Client for the CORE journals endpoints."""

from bibliofabric import validate_model
from bibliofabric._async.resources import attached_request

from ..models import Journal, JournalStats
from .dialect import CoreResource


class JournalsResource(CoreResource[Journal]):
    """Client for the ``/journals`` endpoints and the journals search."""

    path = "journals"
    model = Journal
    entity_type = "journals"

    async def stats(self, id: str | int) -> JournalStats:
        """Return the record counts of one journal."""
        response = await self._client.request(
            "GET", f"{self.path.rstrip('/')}/{self._normalize_id(str(id))}/stats"
        )
        return validate_model(
            JournalStats,
            self._client._parse_body(response),
            request=attached_request(response),
            response=response,
        )


__all__ = ["JournalsResource"]
