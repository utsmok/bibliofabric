"""Resource clients for the JSON-LD record routes of the ISSN Portal.

``/resource/ISSN/{issn}`` and ``/resource/ISSN-L/{issn}`` answer one JSON-LD
node each (content negotiation with ``Accept: application/ld+json``). The
routes have no listing, so the node view below exposes ``get``, ``raw`` and
``exists`` only, and the public :class:`RecordsResource` composes it with the
Portal HTML search for the search verbs.
"""

from collections.abc import AsyncIterator, Mapping, Sequence
from pathlib import Path
from typing import Any, final, override

import httpx
from pydantic import BaseModel

from bibliofabric import Page, Resource, unsupported_operation
from bibliofabric.exceptions import ConfigurationError, NotFoundError

from ..dialect import (
    ISSN_ITEM_DIALECT,
    ISSN_L_TABLE_PATH,
    ISSN_PORTAL_BASE_URL,
)
from ..filters import require_issn
from ..models import IssnLRecord, IssnRecord, SearchHit
from ..parser import parse_issn_l, parse_issn_record
from .search import _PortalSearchView


class _RecordsNodeView[E: BaseModel](Resource[E]):
    """Node view for the Portal record routes: id normalization and raw reads."""

    path = "resource/ISSN"
    dialect = ISSN_ITEM_DIALECT
    batch_size = 0

    @override
    def _normalize_id(self, value: str) -> str:
        """Return the hyphenated uppercase ISSN (``00280836`` to ``0028-0836``)."""
        return require_issn(value)

    async def _fetch_node(
        self, id: str | int, params: Mapping[str, Any] | None = None
    ) -> tuple[dict[str, Any], httpx.Response]:
        """Return the JSON-LD node of ``id`` together with the response."""
        response = await self._client.request("GET", self._item_path(id), params=params)
        return self._client._parse_body(response), response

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

    search = unsupported_operation("search", use="client.records.search()")
    iterate = unsupported_operation("iterate", use="client.records.iterate()")
    collect = unsupported_operation("collect", use="client.records.collect()")
    first = unsupported_operation("first", use="client.records.first()")
    count = unsupported_operation("count", use="client.records.count()")

    @staticmethod
    def _reject_select(select: Any) -> None:
        """Raise when ``select`` is requested; the Portal has no field selection."""
        if select is not None:
            raise ConfigurationError(
                "The ISSN Portal has no field selection; select must stay None."
            )


@final
class RecordsResource:
    """The ISSN Portal records.

    ``get``/``raw``/``exists`` read the ``/resource/ISSN/{issn}`` JSON-LD
    route; the search verbs walk the Portal HTML search. ``batch_get`` is
    not supported because the Portal has no batch route; fetch records one
    by one with :meth:`get`, which costs one paced request per ISSN.
    """

    def __init__(self, client) -> None:
        """Compose the node and search views on the shared client."""
        self._client = client
        self._node_view = _RecordsNodeView[IssnRecord](client)
        self._search_view = _PortalSearchView(client)

    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> IssnRecord:
        """Fetch one ISSN record as a typed :class:`IssnRecord`.

        ``record.raw`` holds the untouched JSON-LD node, so fields the model
        does not know stay reachable. Raises :class:`NotFoundError` when the
        ISSN is valid but unregistered, and :class:`ValidationError` with the
        response attached when the body is not one JSON-LD object.
        """
        self._node_view._reject_select(select)
        node, response = await self._node_view._fetch_node(id, params=params)
        return parse_issn_record(node, response=response)

    async def raw(
        self, id: str | int, params: Mapping[str, Any] | None = None
    ) -> dict[str, Any]:
        """Return the untouched JSON-LD node of ``id``."""
        return await self._node_view.raw(id, params=params)

    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when ``id`` exists; 404 returns ``False``."""
        return await self._node_view.exists(id)

    batch_get = unsupported_operation(
        "batch_get", use="get() per ISSN; the Portal has no batch route"
    )

    async def search(
        self,
        query: str | None = None,
        *,
        fuzzy: bool = False,
        chinese_script: bool = False,
        partner_repositories: Sequence[str] | None = None,
        iso_country: Sequence[str] | None = None,
        media: Sequence[str] | None = None,
        category: Sequence[str] | None = None,
        page: int = 1,
        page_size: int = 20,
        sort: str | Sequence[str] | None = None,
    ) -> Page[SearchHit]:
        """Fetch one page of Portal search results.

        The parameters mirror the public search form: ``query`` is the
        ``search`` field, ``partner_repositories`` takes ``kee``, ``roa`` or
        ``tra``, ``iso_country`` takes ISO 3166-1 alpha-3 codes, ``media``
        takes the medium codes (``ta`` for print, ``cr`` for online), and
        ``category`` takes ``reg`` for confirmed records. ``sort`` reads
        ``"search score"``, ``"title"``, ``"country"`` or ``"issn"`` with
        ``:asc`` or ``:desc`` attached (``sort="title:desc"``). At least one
        criterion is required; sorting flags alone do not search. A bare
        string for a sequence parameter counts as one value. ``page_size``
        must be one of the sizes the form serves (20/30/50/100); any other
        value answers a page without a result list, so the client rejects it
        up front.
        """
        return await self._search_view.search(
            query,
            fuzzy=fuzzy,
            chinese_script=chinese_script,
            partner_repositories=partner_repositories,
            iso_country=iso_country,
            media=media,
            category=category,
            page=page,
            page_size=page_size,
            sort=sort,
        )

    def iterate(
        self,
        query: str | None = None,
        *,
        fuzzy: bool = False,
        chinese_script: bool = False,
        partner_repositories: Sequence[str] | None = None,
        iso_country: Sequence[str] | None = None,
        media: Sequence[str] | None = None,
        category: Sequence[str] | None = None,
        page_size: int = 20,
        sort: str | Sequence[str] | None = None,
        limit: int | None = None,
    ) -> AsyncIterator[SearchHit]:
        """Iterate over all hits of the search, page by page.

        Stops at ``limit`` hits, on an empty page, or when the ``total``
        results were seen. Each page costs one paced request. ``limit=0``
        yields nothing and sends no request; a negative ``limit`` raises
        :class:`ConfigurationError` before any request.
        """
        return self._search_view.iterate(
            query,
            fuzzy=fuzzy,
            chinese_script=chinese_script,
            partner_repositories=partner_repositories,
            iso_country=iso_country,
            media=media,
            category=category,
            page_size=page_size,
            sort=sort,
            limit=limit,
        )

    async def collect(
        self,
        query: str | None = None,
        *,
        fuzzy: bool = False,
        chinese_script: bool = False,
        partner_repositories: Sequence[str] | None = None,
        iso_country: Sequence[str] | None = None,
        media: Sequence[str] | None = None,
        category: Sequence[str] | None = None,
        page_size: int = 20,
        sort: str | Sequence[str] | None = None,
        limit: int | None = None,
    ) -> list[SearchHit]:
        """Collect ``iterate()`` output into a list, optionally bounded."""
        return await self._search_view.collect(
            query,
            fuzzy=fuzzy,
            chinese_script=chinese_script,
            partner_repositories=partner_repositories,
            iso_country=iso_country,
            media=media,
            category=category,
            page_size=page_size,
            sort=sort,
            limit=limit,
        )

    async def first(
        self,
        query: str | None = None,
        *,
        fuzzy: bool = False,
        chinese_script: bool = False,
        partner_repositories: Sequence[str] | None = None,
        iso_country: Sequence[str] | None = None,
        media: Sequence[str] | None = None,
        category: Sequence[str] | None = None,
        sort: str | Sequence[str] | None = None,
    ) -> SearchHit | None:
        """Return the first hit of the search, or ``None`` when there is none.

        One request for a page of 20 hits, the smallest size the form
        serves.
        """
        return await self._search_view.first(
            query,
            fuzzy=fuzzy,
            chinese_script=chinese_script,
            partner_repositories=partner_repositories,
            iso_country=iso_country,
            media=media,
            category=category,
            sort=sort,
        )

    async def count(
        self,
        query: str | None = None,
        *,
        fuzzy: bool = False,
        chinese_script: bool = False,
        partner_repositories: Sequence[str] | None = None,
        iso_country: Sequence[str] | None = None,
        media: Sequence[str] | None = None,
        category: Sequence[str] | None = None,
    ) -> int:
        """Return the number of hits the Portal reports for the search."""
        return await self._search_view.count(
            query,
            fuzzy=fuzzy,
            chinese_script=chinese_script,
            partner_repositories=partner_repositories,
            iso_country=iso_country,
            media=media,
            category=category,
        )


class IssnLResource(_RecordsNodeView[IssnLRecord]):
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
        record = await RecordsResource(self._client).get(id)
        if record.issn_l is None:
            raise NotFoundError(f"The ISSN Portal lists no ISSN-L cluster for {id!r}.")
        return record.issn_l

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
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


__all__ = ["IssnLResource", "RecordsResource", "_RecordsNodeView"]
