"""Client for the add-forge request routes of the archive API."""

from typing import Any

from bibliofabric import unsupported_operation

from ..models import AddForgeRequest
from .resources import SoftwareHeritageResource


class ForgeRequestsResource(SoftwareHeritageResource[AddForgeRequest]):
    """Client for the ``/add-forge/request/`` routes.

    The read routes report the status of add-forge-now requests; creating a
    request is a POST write and out of scope.
    """

    path = "add-forge/request"
    model = AddForgeRequest
    batch_size = 0

    async def get(
        self, id: str | int, *, select: Any = None, params: Any = None
    ) -> AddForgeRequest:
        """Return one add-forge request by its numeric id.

        The route answers ``404`` for a request id nobody can read anonymously.
        """
        del select, params
        return await self._get_one(f"add-forge/request/get/{id}/", AddForgeRequest)

    async def list_requests(self, *, limit: int | None = None) -> list[AddForgeRequest]:
        """Return the most recent add-forge requests across all forges.

        The route answers a plain list; ``limit`` bounds the number of rows
        the archive returns.
        """
        return await self._get_list(
            "add-forge/request/list/",
            AddForgeRequest,
            params={"limit": limit} if limit is not None else None,
        )

    search = unsupported_operation("search")
    iterate = unsupported_operation("iterate")
    collect = unsupported_operation("collect")
    count = unsupported_operation("count")
    batch_get = unsupported_operation("batch_get")


__all__ = ["ForgeRequestsResource"]
