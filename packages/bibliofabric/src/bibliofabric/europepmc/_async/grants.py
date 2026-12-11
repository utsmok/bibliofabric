"""Client for the Europe PMC grants (Grist) API."""

from collections.abc import AsyncIterator, Mapping
from typing import Any
from urllib.parse import quote

from bibliofabric import BaseApiClient, attached_request, validate_model
from bibliofabric._async.resources import _walk_pages
from bibliofabric.exceptions import ConfigurationError
from bibliofabric.paging import Page

from ..models import GrantRecord, GrantsResponse
from .resources import GRIST_API_BASE_URL


class GrantsResource:
    """Client for the grants RESTful (Grist) API.

    The Grist database holds the grants of the Europe PMC funders. Its query
    endpoint lives at ``https://www.ebi.ac.uk/europepmc/GristAPI/rest/get``
    and carries the query in the path (``query=malaria``). Paging uses the
    ``page`` parameter; the route has no ``pageSize`` (a ``pageSize`` query
    parameter is concatenated into the query string, which breaks the query).
    """

    def __init__(self, client: BaseApiClient) -> None:
        """Build the grants client over an owning :class:`EuropePmcClient`."""
        self._client = client

    async def search(
        self, query: str, *, page: int = 1, params: Mapping[str, Any] | None = None
    ) -> Page[GrantRecord]:
        """Search the grants database and return one typed page.

        Args:
            query: Grist query string (free text or a field query such as
                ``"ga:Wellcome Trust"`` for a grant agency).
            page: 1-based page number; each page carries a fixed record set.
            params: Extra Grist parameters, glued into the query path the
                way the route needs them (never sent as a ``?`` query
                string, which breaks Grist).

        Returns:
            One page of :class:`GrantRecord` objects; ``total`` is the
            ``hitCount`` the API reports (a JSON string upstream, read as
            an int). The route pages by page number, so ``next_cursor`` is
            always ``None``.

        Raises:
            ConfigurationError: ``page`` is below 1.
        """
        if page < 1:
            raise ConfigurationError(f"page must be at least 1, got {page}.")
        response = await self._get(query, page, params)
        records = (
            response.record_list.record if response.record_list is not None else []
        ) or []
        total = (
            int(response.hit_count)
            if response.hit_count is not None and response.hit_count.isdigit()
            else None
        )
        return Page(results=records, total=total, page=page)

    def iterate(
        self, query: str, *, limit: int | None = None
    ) -> AsyncIterator[GrantRecord]:
        """Yield grant records page by page until the record list empties.

        The Grist route has no cursor, so the client walks ``page=1, 2, ...``
        and stops on the first page without records. ``limit`` bounds the
        number of records (like the other iterators of this package);
        ``limit=0`` sends no request.
        """
        if limit is not None and limit < 0:
            raise ConfigurationError(f"limit must be non-negative, got {limit}.")

        async def fetch_page(state: str | None) -> tuple[list[GrantRecord], str | None]:
            page = int(state) if state is not None else 1
            response = await self._get(query, page, None)
            records = (
                response.record_list.record if response.record_list is not None else []
            ) or []
            return records, str(page + 1) if records else None

        return _walk_pages(fetch_page, lambda record: record, limit=limit)

    async def collect(
        self, query: str, *, limit: int | None = None
    ) -> list[GrantRecord]:
        """Collect ``iterate()`` output into a list, optionally bounded."""
        if limit is not None and limit < 0:
            raise ConfigurationError(f"limit must be non-negative, got {limit}.")
        return [record async for record in self.iterate(query, limit=limit)]

    async def first(self, query: str) -> GrantRecord | None:
        """Return the first grant of the search, or ``None`` when there is none."""
        page = await self.search(query)
        return page.results[0] if page.results else None

    async def count(self, query: str) -> int:
        """Return the ``hitCount`` total of the search.

        Raises:
            ConfigurationError: when the API answers no ``hitCount``.
        """
        page = await self.search(query)
        if page.total is None:
            raise ConfigurationError(
                f"{type(self).__name__}.count() cannot report a total: the "
                "API answered no hitCount for this query."
            )
        return page.total

    async def _get(
        self, query: str, page: int, params: Mapping[str, Any] | None
    ) -> GrantsResponse:
        """Send one GET against the Grist API base URL."""
        # Grist wants the parameters glued to the query path with '&', not a
        # '?'-style query string: '/get/query=malaria&format=json&page=1'.
        # With '?' the route content-negotiates instead and answers 406 for
        # Accept: application/json, and answers XML regardless of the format
        # parameter when the negotiation succeeds.
        segments = [f"query={quote(query, safe='')}", "format=json", f"page={page}"]
        for key, value in (params or {}).items():
            segments.append(f"{quote(str(key), safe='')}={quote(str(value), safe='')}")
        response = await self._client.request(
            "GET",
            f"{GRIST_API_BASE_URL}/" + "&".join(segments),
            headers={"Accept": "*/*"},
        )
        body = self._client._parse_body(response)
        return validate_model(
            GrantsResponse,
            body,
            request=attached_request(response),
            response=response,
        )


__all__ = ["GrantsResource"]
