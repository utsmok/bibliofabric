"""Clients for the RAiD search routes and the service point directory."""

import re
from collections.abc import AsyncIterator, Callable, Mapping, Sequence
from typing import Any, override
from urllib.parse import quote

from pydantic import BaseModel

from bibliofabric import OnError, attached_request, validate_model
from bibliofabric._async.resources import _check_on_error, _walk_pages
from bibliofabric.exceptions import APIError, ConfigurationError, ValidationError

from ..dialect import RAID_MAX_PAGE_SIZE, RAID_MAX_QUERY_CHARS
from ..models import Raid, ServicePoint
from .resources import RaidResource

_PREFIX_PATTERN = r"\d+(?:\.\d+)+"


def _check_query(query: str | None) -> None:
    """Reject a ``q`` longer than the upstream cap before sending.

    A longer ``q`` (or one with an unbalanced double quote) is a 400
    answer, so the client refuses the over-long keyword up front.
    """
    if query is not None and len(query) > RAID_MAX_QUERY_CHARS:
        raise ConfigurationError(
            f"query carries {len(query)} characters; the upstream cap for "
            f"q is {RAID_MAX_QUERY_CHARS}."
        )


def _check_prefix(prefix: str) -> str:
    """Return the bare handle prefix of a service point.

    Raises:
        ConfigurationError: The value is not a bare dotted prefix such as
            ``10.26259``.
    """
    stripped = prefix.strip()
    if not re.fullmatch(_PREFIX_PATTERN, stripped):
        raise ConfigurationError(
            "by_prefix() needs a bare RAiD handle prefix, a dotted naming "
            f"authority such as '10.26259', got {prefix!r}."
        )
    return stripped


class RaidsResource(RaidResource[Raid]):
    """Client for the ``/raid/`` routes.

    Search covers the federated open-access dataset. Every match returns
    the complete RAiD metadata record. ``updated_since`` and
    ``created_since`` take epoch seconds or ISO 8601 (a date means
    midnight UTC, a date-time needs a time zone) and narrow a search to
    records changed or created at or after the time; for incremental
    syncs, pass ``sources.syncFrom`` of the previous crawl, available as
    ``page.meta["sources"]["syncFrom"]``.
    """

    path = "raid"
    model = Raid
    batch_size = 0

    @override
    async def search(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
        updated_since: str | None = None,
        created_since: str | None = None,
    ) -> Any:
        """Fetch one page of RAiDs as a typed :class:`~bibliofabric.paging.Page`.

        ``query`` is the ``q`` keyword search over every title and
        description: whole words, ignoring case and accents; any word may
        match, and double quotes define a phrase. ``filters`` carries at
        most one identifier filter (``raid``, ``orcid``, ``ror``, ``doi``,
        ``related_raid``, ``geonames``, ``openstreetmap``, ``webarchive``,
        ``isni``, ``isbn``, ``ark``, or ``rrid``); it combines with
        ``query``, ``updated_since``, and ``created_since``.
        :attr:`Page.meta` carries the ``sources`` block of the federated
        dataset and the ``pageInfo`` paging state.

        Raises:
            ConfigurationError: ``sort``, ``select``, or ``page`` is set,
                or ``filters`` carries more than one identifier filter,
                or ``query`` is longer than
                :data:`~bibliofabric.raid.dialect.RAID_MAX_QUERY_CHARS`.
                The API has no such parameters, so the client sends no
                request.
        """
        _check_query(query)
        return await super().search(
            filters,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=self._time_options(
                params,
                updated_since=updated_since,
                created_since=created_since,
            ),
        )

    @override
    def iterate(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
        params: Mapping[str, Any] | None = None,
        updated_since: str | None = None,
        created_since: str | None = None,
    ) -> AsyncIterator[Raid]:
        """Iterate over all matching RAiDs, page by page.

        Accepts the arguments of :meth:`search`; ``limit`` bounds the
        number of records and ``on_page(page_number, next_cursor)``
        checkpoints progress. Pass a ``cursor`` from a previous crawl to
        resume it.
        """
        _check_query(query)
        return super().iterate(
            filters,
            query=query,
            sort=sort,
            select=select,
            page_size=page_size,
            limit=limit,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            on_page=on_page,
            params=self._time_options(
                params,
                updated_since=updated_since,
                created_since=created_since,
            ),
        )

    @override
    async def collect(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        limit: int | None = None,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
        params: Mapping[str, Any] | None = None,
        updated_since: str | None = None,
        created_since: str | None = None,
    ) -> list[Raid]:
        """Collect :meth:`iterate` output into a list, optionally bounded."""
        return await super().collect(
            filters,
            limit=limit,
            query=query,
            sort=sort,
            select=select,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            on_page=on_page,
            params=self._time_options(
                params,
                updated_since=updated_since,
                created_since=created_since,
            ),
        )

    @override
    async def first(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page_size: int | None = 1,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
        updated_since: str | None = None,
        created_since: str | None = None,
    ) -> Raid | None:
        """Return the first matching RAiD, or ``None`` when there is none."""
        return await super().first(
            filters,
            query=query,
            sort=sort,
            select=select,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=self._time_options(
                params,
                updated_since=updated_since,
                created_since=created_since,
            ),
        )

    @override
    async def count(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        params: Mapping[str, Any] | None = None,
        updated_since: str | None = None,
        created_since: str | None = None,
    ) -> int:
        """Return ``totalCount``: every RAiD matching the query, all pages."""
        return await super().count(
            filters,
            query=query,
            params=self._time_options(
                params,
                updated_since=updated_since,
                created_since=created_since,
            ),
        )

    async def by_prefix(
        self,
        prefix: str,
        *,
        updated_since: str | None = None,
        created_since: str | None = None,
        page_size: int | None = None,
        limit: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> list[Raid]:
        """List every RAiD minted under one service point's handle prefix.

        The route is ``/raid/{prefix}/``. It pages like the search route,
        so ``limit`` (page size, at most 100), the sync windows, and
        ``on_page`` behave as in :meth:`search`; ``limit`` bounds the
        number of records collected.

        Raises:
            ConfigurationError: ``prefix`` is not a bare dotted prefix
                such as ``10.26259``.
        """
        _check_on_error(on_error)
        if page_size is not None and not 1 <= page_size <= RAID_MAX_PAGE_SIZE:
            raise ConfigurationError(
                f"page_size must be between 1 and {RAID_MAX_PAGE_SIZE}, "
                f"got {page_size}."
            )
        path = f"{self.path.rstrip('/')}/{quote(_check_prefix(prefix), safe='')}/"
        query_params: dict[str, Any] = dict(
            self._time_options(
                params,
                updated_since=updated_since,
                created_since=created_since,
            )
        )

        async def fetch_page(
            cursor: str | None,
        ) -> tuple[list[Any], str | None]:
            merged = dict(query_params)
            if page_size is not None:
                merged["limit"] = page_size
            if cursor is not None:
                merged["cursor"] = cursor
            response = await self._client.request("GET", path, params=merged)
            body = self._client._parse_body(response)
            with self._unwrap_context(response):
                records = self._validate_records(
                    self._unwrapper.results(body),
                    on_error=on_error,
                    failures=failures,
                    request=attached_request(response),
                    response=response,
                )
            return records, self._next_cursor(response, body)

        return [
            record
            async for record in _walk_pages(
                fetch_page, lambda record: record, limit=limit, on_page=on_page
            )
        ]


class ServicePointsResource:
    """Client for the ``/service-point/`` directory.

    The route is unpaged and answers one JSON array with every service
    point of the federated agencies; each entry carries the service
    point's ``id``, ``name``, and ``identifierOwner`` ROR only.
    """

    def __init__(self, client: Any) -> None:
        """Build the directory client over an owning :class:`RaidClient`."""
        self._client = client

    async def list(
        self, *, params: Mapping[str, Any] | None = None
    ) -> list[ServicePoint]:
        """Return every service point of the federated registration agencies."""
        response = await self._client.request("GET", "service-point/", params=params)
        body = self._client._parse_body(response)
        if not isinstance(body, list):
            raise APIError(
                "The service point directory answered no JSON array.",
                request=attached_request(response),
                response=response,
            )
        return [
            validate_model(
                ServicePoint, record, request=response.request, response=response
            )
            for record in body
        ]


__all__ = ["RaidsResource", "ServicePointsResource"]
