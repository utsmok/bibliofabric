"""Client for the OAPEN works endpoints: search, items, handles."""

from collections.abc import Mapping, Sequence
from typing import Any, override

from bibliofabric import (
    Resource,
    attached_request,
    unsupported_operation,
    validate_model,
)
from bibliofabric.exceptions import ConfigurationError

from ..dialect import OAPEN_DIALECT
from ..ids import normalize_handle
from ..models import OapenWork


class WorksResource(Resource[OapenWork]):
    """Client for the OAPEN REST search: books and chapters of the directory.

    The search route answers a JSON array of items and no total, so
    ``count()`` is not available; walk ``search()`` or ``iterate()`` for
    complete result sets. Records arrive with full metadata and bitstream
    lists because the resource always requests ``expand=metadata,bitstreams``.
    """

    dialect = OAPEN_DIALECT
    path = "items"
    model = OapenWork

    count = unsupported_operation("count", use="search() and len(page.results)")

    @override
    def _search_path(self, query: str | None) -> str:
        return "search"

    @override
    def _default_params(self) -> Mapping[str, Any]:
        params: dict[str, Any] = {"expand": "metadata,bitstreams"}
        apikey = getattr(self._client.settings, "apikey", None)
        if apikey:
            params["apikey"] = apikey
        return params

    @override
    def _format_sort(self, sort: str | Sequence[str]) -> dict[str, str]:
        """Send ``sort=field|asc``; the API pipes field and direction."""
        value = sort if isinstance(sort, str) else ",".join(sort)
        parts = [part.strip() for part in value.split(",") if part.strip()]
        converted = []
        for part in parts:
            field, sep, direction = part.rpartition(":")
            converted.append(f"{field}|{direction}" if sep else part)
        return {self.dialect.sort_param or "sort": ",".join(converted)}

    async def by_handle(
        self,
        handle: str,
        *,
        params: Mapping[str, Any] | None = None,
    ) -> OapenWork:
        """Return one item by its handle, in any common spelling.

        The handle routes of DSpace answer the item object with full
        metadata when ``params`` carries ``expand=metadata,bitstreams``.
        """
        path = f"handle/{normalize_handle(handle)}"
        response = await self._client.request(
            "GET", path, params=dict(params) if params else None
        )
        body = self._client._parse_body(response)
        if not isinstance(body, dict):
            raise ConfigurationError(
                f"The handle route answered {type(body).__name__} instead of a JSON "
                "object."
            )
        return validate_model(
            OapenWork, body, request=attached_request(response), response=response
        )


__all__ = ["WorksResource"]
