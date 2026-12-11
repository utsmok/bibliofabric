"""Client for the provenance routes of the archive API."""

from collections.abc import Sequence

from bibliofabric import attached_request, unsupported_operation
from bibliofabric.exceptions import APIError

from ..ids import swhid_path
from .resources import SoftwareHeritageResource


class ProvenanceResource(SoftwareHeritageResource):
    """Client for the ``/provenance/`` routes.

    Both routes answer strings: a qualified SWHID that names the release or
    revision anchoring the target and the origin that holds it. The routes
    answer ``401`` without authentication on the production archive, so
    anonymous callers see ``AuthenticationError``.
    """

    path = "provenance"
    batch_size = 0

    async def whereis(self, swhid: str) -> str:
        """Return the qualified SWHID with provenance info for one core SWHID."""
        response = await self._client.request(
            "GET", f"provenance/whereis/{swhid_path(swhid)}/"
        )
        payload = self._client._parse_body(response)
        if not isinstance(payload, str):
            raise APIError(
                f"The provenance whereis route answered "
                f"{type(payload).__name__} instead of a JSON string.",
                body=payload,
                request=attached_request(response),
                response=response,
            )
        return payload

    async def whereare(self, swhids: Sequence[str]) -> list[str]:
        """Return the qualified SWHIDs with provenance info for many core SWHIDs.

        One request carries the SWHIDs as a JSON array; the answer is an
        array of qualified SWHIDs in the same order as the input.
        """
        body = [swhid_path(swhid) for swhid in swhids]
        response = await self._client.request(
            "POST", "provenance/whereare/", json=body, retry=True
        )
        payload = self._client._parse_body(response)
        if not isinstance(payload, list):
            raise APIError(
                f"Provenance whereare expected a list answer, got "
                f"{type(payload).__name__}.",
                body=payload,
                request=attached_request(response),
                response=response,
            )
        return [str(item) for item in payload]

    get = unsupported_operation("get", use="whereis() for one SWHID")
    search = unsupported_operation("search")
    iterate = unsupported_operation("iterate")
    collect = unsupported_operation("collect")
    count = unsupported_operation("count")
    batch_get = unsupported_operation("batch_get", use="whereare() for many SWHIDs")


__all__ = ["ProvenanceResource"]
