"""Client for the ``/known/`` existence-check route."""

from collections.abc import Sequence

from bibliofabric import attached_request, unsupported_operation, validate_model
from bibliofabric.exceptions import APIError, ConfigurationError

from ..dialect import KNOWN_BATCH_CAP
from ..ids import swhid_path
from ..models import KnownCheck
from .resources import SoftwareHeritageResource


class KnownResource(SoftwareHeritageResource[KnownCheck]):
    """Client for the ``/known/`` route.

    The route takes a JSON array of SWHIDs and answers one ``known`` flag per
    SWHID, keyed by the SWHID as sent.
    """

    path = "known"
    model = KnownCheck
    batch_size = 0

    async def check(self, swhids: Sequence[str]) -> dict[str, KnownCheck]:
        """Check which SWHIDs are present in the archive.

        One request carries at most 1000 SWHIDs; a longer input is split into
        chunks of that size. The result maps every input SWHID to its
        ``KnownCheck``.
        """
        if isinstance(swhids, str):
            raise ConfigurationError(
                "swhids must be a sequence of SWHID strings, not a single str."
            )
        swhids = list(swhids)
        if not swhids:
            return {}
        chunks = [
            swhids[start : start + KNOWN_BATCH_CAP]
            for start in range(0, len(swhids), KNOWN_BATCH_CAP)
        ]
        checks: dict[str, KnownCheck] = {}
        for chunk in chunks:
            body = [swhid_path(swhid) for swhid in chunk]
            response = await self._client.request(
                "POST", "known/", json=body, retry=True
            )
            payload = self._client._parse_body(response)
            request = attached_request(response)
            if not isinstance(payload, dict):
                raise APIError(
                    "The known answer is not a JSON object.",
                    request=request,
                    response=response,
                )
            for swhid, flag in payload.items():
                checks[swhid] = validate_model(
                    KnownCheck, flag, request=request, response=response
                )
        return checks

    get = unsupported_operation("get", use="check() for existence flags")
    search = unsupported_operation("search")
    iterate = unsupported_operation("iterate")
    collect = unsupported_operation("collect")
    count = unsupported_operation("count")
    batch_get = unsupported_operation("batch_get", use="check() for existence flags")


__all__ = ["KnownResource"]
