"""Types resource: ``/types`` and the ``/types/{id}/works`` scope."""

from collections.abc import Mapping
from typing import Any
from urllib.parse import quote

from pydantic import BaseModel

from ..dialect import CrossrefUnpagedDialect
from ..models import CrossrefType
from .dialect import CrossrefResource
from .works import WorksResource, scoped_works


class TypesResource(CrossrefResource[CrossrefType]):
    """Typed client for the Crossref ``/types`` routes.

    The type list serves no ``query``, ``filter``, ``sort``, or ``select``;
    any of those parameters is rejected client-side. Crossref ignores
    ``rows`` and ``offset`` on ``/types`` and always returns the complete
    list in one response, so ``dialect`` is :data:`CrossrefUnpagedDialect`
    and ``count()`` and ``iterate()`` issue a single unpaged fetch.
    """

    path = "types"
    model = CrossrefType
    dialect = CrossrefUnpagedDialect

    def works(self, type_id: str | int) -> WorksResource:
        """Return a works resource bound to ``types/{id}/works``.

        Repeated calls with the same type id return the same object.
        """
        type_id = quote(str(type_id).strip(), safe="")
        return scoped_works(
            self,
            f"types/{type_id}/works",
            lambda: WorksResource(self._client, path=f"types/{type_id}/works"),
        )

    async def count(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> int:
        """Return the total number of Crossref work types (single unpaged fetch)."""
        query_params = self._search_params(filters=filters, query=query, params=params)
        response = await self._client.request(
            "GET", self.path, params=query_params or None
        )
        body = self._client._parse_body(response)
        unwrapper = self._client._unwrapper
        total = unwrapper.total(body)
        return total if total is not None else len(unwrapper.results(body))
