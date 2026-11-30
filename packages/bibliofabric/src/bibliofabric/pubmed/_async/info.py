"""Resource for ``einfo.fcgi``: the database metadata of the E-utilities."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import httpx

from bibliofabric import attached_request, validate_model
from bibliofabric.exceptions import NotFoundError

from ..config import common_params
from ..models import DbInfo

if TYPE_CHECKING:
    from .client import PubmedClient


class InfoResource:
    """Database metadata through ``einfo.fcgi`` (JSON)."""

    def __init__(self, client: PubmedClient) -> None:
        """Build the resource over an owning :class:`PubmedClient`."""
        self._client = client

    async def database(
        self, db: str = "pubmed", *, params: dict[str, Any] | None = None
    ) -> DbInfo:
        """Return the metadata of one database: its record count, build
        identifier, searchable fields, and cross-database links.

        An unknown database name raises
        :class:`bibliofabric.exceptions.NotFoundError` (the API answers a
        200 envelope with no ``dbinfo``).
        """
        response = await self._get({"db": db, **(params or {})})
        body = self._client._parse_body(response)
        infos = (
            body.get("einforesult", {}).get("dbinfo")
            if isinstance(body, dict)
            else None
        )
        if not infos:
            raise NotFoundError(f"einfo answered no metadata for db {db!r}.")
        return validate_model(
            DbInfo,
            infos[0],
            request=attached_request(response),
            response=response,
        )

    async def databases(self, *, params: dict[str, Any] | None = None) -> list[str]:
        """Return the names of every E-utilities database (one request
        without ``db``)."""
        response = await self._get({**(params or {})})
        body = self._client._parse_body(response)
        if not isinstance(body, dict):
            return []
        dblist = body.get("einforesult", {}).get("dblist")
        return [str(db) for db in dblist] if isinstance(dblist, list) else []

    async def _get(self, extra: dict[str, Any]) -> httpx.Response:
        """Send one GET against ``einfo.fcgi``."""
        settings = self._client._pubmed_settings
        wire = {
            "retmode": "json",
            **common_params(settings),
            **{key: value for key, value in extra.items() if value is not None},
        }
        return await self._client.request("GET", "einfo.fcgi", params=wire)


__all__ = ["InfoResource"]
