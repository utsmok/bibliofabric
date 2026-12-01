"""Client for the ``/{id}.json`` record routes of the MeSH RDF API."""

from typing import Any, override

import httpx

from bibliofabric import Resource, unsupported_operation
from bibliofabric.exceptions import NotFoundError

from ..dialect import MESH_DIALECT
from ..ids import normalize_mesh_id
from ..models import MeshRecord


class RecordsResource(Resource[MeshRecord]):
    """Client for the record routes: one MeSH resource per id.

    ``get("D000001")`` answers the descriptor, ``get("Q000188")`` a
    qualifier, ``get("T009957")`` an entry term, and ``get("C063233")`` a
    supplementary concept. The route serves RDF as JSON-LD
    (``application/rdf+json``); the predicates stay unmodeled under their
    JSON-LD keys on :class:`~bibliofabric.mesh.models.MeshRecord`.

    The route answers HTTP 200 with an empty JSON object for ids that
    carry no data in the queried graph (unknown or retired ids), so the
    client raises :class:`NotFoundError` for those answers instead of
    validating an empty record.
    """

    path = "mesh"
    model = MeshRecord
    dialect = MESH_DIALECT
    batch_size = 0

    search = unsupported_operation("search", use="get(id) or client.lookup")
    iterate = unsupported_operation("iterate", use="get(id) or client.lookup")
    collect = unsupported_operation("collect", use="get(id) or client.lookup")
    first = unsupported_operation("first", use="get(id) or client.lookup")
    count = unsupported_operation("count", use="get(id) or client.lookup")

    @override
    def _item_path(self, id: str | int) -> str:
        return f"{normalize_mesh_id(str(id))}.json"

    @override
    def _validate(
        self,
        data: Any,
        *,
        request: httpx.Request | None = None,
        response: httpx.Response | None = None,
    ) -> MeshRecord:
        if isinstance(data, dict) and not data:
            raise NotFoundError(
                "MeSH carries no record data for this id; the route answered "
                "an empty JSON-LD document.",
                request=request,
                response=response,
            )
        return super()._validate(data, request=request, response=response)

    @override
    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when the id carries record data.

        The probe sends one ``GET``; ``HEAD`` cannot decide existence
        because the route answers HTTP 200 with an empty document for
        missing ids.
        """
        try:
            await self.get(id)
        except NotFoundError:
            return False
        return True


__all__ = ["RecordsResource"]
