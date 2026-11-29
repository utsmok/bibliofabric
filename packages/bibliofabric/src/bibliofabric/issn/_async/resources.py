"""Resource clients for the JSON-LD record routes of the ISSN Portal.

``/resource/ISSN/{issn}`` and ``/resource/ISSN-L/{issn}`` answer one JSON-LD
node each (content negotiation with ``Accept: application/ld+json``). The
routes have no listing, so the clients below expose ``get``, ``raw`` and
``exists`` only; every inherited entry point that needs a list route is
blocked at the class level.
"""

from collections.abc import Mapping
from pathlib import Path
from typing import Any, override

import httpx
from pydantic import BaseModel

from bibliofabric import ResourceClient, unsupported_operation
from bibliofabric.exceptions import ConfigurationError, NotFoundError

from ..dialect import (
    ISSN_ITEM_DIALECT,
    ISSN_L_TABLE_PATH,
    ISSN_PORTAL_BASE_URL,
)
from ..filters import require_issn
from ..models import IssnLRecord, IssnRecord
from ..parser import parse_issn_l, parse_issn_record


class IssnResourceClient[E: BaseModel](ResourceClient[E]):
    """Base client for the Portal record routes: id normalization and raw reads."""

    dialect = ISSN_ITEM_DIALECT
    batch_size = 0

    @override
    def normalize_id(self, value: str) -> str:
        """Return the hyphenated uppercase ISSN (``00280836`` to ``0028-0836``)."""
        return require_issn(value)

    async def _fetch_node(
        self, id: str | int, params: Mapping[str, Any] | None = None
    ) -> tuple[dict[str, Any], httpx.Response]:
        """Return the JSON-LD node of ``id`` together with the response."""
        response = await self._client.request("GET", self.item_path(id), params=params)
        return self._client.parse_json(response), response

    async def raw(
        self, id: str | int, params: Mapping[str, Any] | None = None
    ) -> dict[str, Any]:
        """Return the untouched JSON-LD node of ``id``.

        Use this when a new Portal field is not in the typed model yet.
        """
        node, _ = await self._fetch_node(id, params)
        return node

    @override
    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when ``id`` exists; 404 returns ``False``.

        Uses ``GET``; the Portal answers a check-digit failure with 400, but
        such values never reach the network because :func:`require_issn`
        rejects them first.
        """
        try:
            await self.raw(id)
        except NotFoundError:
            return False
        return True

    search = unsupported_operation("search", use="client.search.page()")
    iterate = unsupported_operation("iterate", use="client.search.iterate()")
    collect = unsupported_operation("collect", use="list(client.search.iterate())")
    first = unsupported_operation("first", use="next(client.search.iterate())")
    count = unsupported_operation("count", use="client.search.count()")

    @staticmethod
    def _reject_select(select: Any) -> None:
        """Raise when ``select`` is requested; the Portal has no field selection."""
        if select is not None:
            raise ConfigurationError(
                "The ISSN Portal has no field selection; select must stay None."
            )


class RecordsClient(IssnResourceClient[IssnRecord]):
    """Client for the ``/resource/ISSN/{issn}`` record route."""

    path = "resource/ISSN"
    model = IssnRecord

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Any = None,
        params: Any = None,
    ) -> IssnRecord:
        """Fetch one ISSN record as a typed :class:`IssnRecord`.

        ``record.raw`` holds the untouched JSON-LD node, so fields the model
        does not know stay reachable. Raises :class:`NotFoundError` when the
        ISSN is valid but unregistered, and :class:`ValidationError` with the
        response attached when the body is not one JSON-LD object.
        """
        self._reject_select(select)
        node, response = await self._fetch_node(id, params=params)
        return parse_issn_record(node, response=response)


class IssnLClient(IssnResourceClient[IssnLRecord]):
    """Client for the ``/resource/ISSN-L/{issn}`` record route.

    ``get``, ``raw`` and ``exists`` accept the ISSN-L value itself or any
    ISSN of the cluster (the print or the online medium). The Portal serves
    the route only under the ISSN-L value; a member ISSN answers 404, so
    the client resolves it through the record route (one extra request on
    that path) and retries with the cluster value.
    """

    path = "resource/ISSN-L"
    model = IssnLRecord

    @override
    async def _fetch_node(
        self, id: str | int, params: Mapping[str, Any] | None = None
    ) -> tuple[dict[str, Any], httpx.Response]:
        """Return the ISSN-L node of ``id``, resolving a member ISSN first."""
        try:
            return await super()._fetch_node(id, params=params)
        except NotFoundError:
            pass
        issn_l = await self._issn_l_of_record(str(id))
        return await super()._fetch_node(issn_l, params=params)

    @override
    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when ``id`` names a cluster, directly or as a member."""
        try:
            await self._fetch_node(id)
        except NotFoundError:
            return False
        return True

    async def _issn_l_of_record(self, id: str) -> str:
        """Return the ISSN-L value the record route lists for ``id``.

        Raises :class:`NotFoundError` when the record route does not know
        ``id`` either, or when the record carries no ``#ISSN-L`` node.
        """
        record = await RecordsClient(self._client).get(id)
        if record.issn_l is None:
            raise NotFoundError(f"The ISSN Portal lists no ISSN-L cluster for {id!r}.")
        return record.issn_l

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Any = None,
        params: Any = None,
    ) -> IssnLRecord:
        """Fetch one ISSN-L node as a typed :class:`IssnLRecord`.

        Accepts the ISSN-L value or a member ISSN; a member resolves through
        the record route. ``record.raw`` holds the untouched JSON-LD node.
        Raises :class:`NotFoundError` when the ISSN is valid but
        unregistered, and :class:`ValidationError` with the response
        attached when the body is not one JSON-LD object.
        """
        self._reject_select(select)
        node, response = await self._fetch_node(id, params=params)
        return parse_issn_l(node, response=response)

    async def download_table(self, dest: Path | str) -> Path:
        """Stream the public ISSN-L table zip to ``dest`` and return the path.

        The table maps every assigned ISSN to its ISSN-L (about 27 MB zipped
        on 2026-11-28). Read it with :func:`bibliofabric.issn.iter_issn_to_issn_l` or
        :func:`bibliofabric.issn.iter_issn_l_clusters`. The URL follows the client
        ``base_url``, the download sends ``Accept: application/zip``, and the
        body lands in a temporary file that replaces ``dest`` only once it is
        complete, so an interrupted download leaves no partial file. Creates
        parent directories and overwrites an existing file.
        """
        base = self._client.base_url.rstrip("/")
        if base == ISSN_PORTAL_BASE_URL:
            url: str = ISSN_L_TABLE_PATH
        else:
            url = f"{base}/{ISSN_L_TABLE_PATH}"
        return await self._client.download(
            url, dest, headers={"Accept": "application/zip, */*"}
        )


__all__ = ["IssnLClient", "RecordsClient", "IssnResourceClient"]
