"""Resource for the Title Word Abbreviation table (``/ltwa``).

The LTWA page renders one table per request; this resource fetches the
page and parses it with :func:`bibliofabric.issn.ltwa_parser.parse_ltwa_page`.
"""

from collections.abc import AsyncIterator, Sequence

import httpx

from bibliofabric import BaseApiClient, Page, unsupported_operation
from bibliofabric._async.resources import walk_pages
from bibliofabric.exceptions import ConfigurationError

from .._util import _sequence, parse_sort
from ..dialect import (
    DEFAULT_LTWA_PAGE_SIZE,
    LTWA_PAGE_SIZES,
    LTWA_SORT_FIELDS,
    LTWA_SORT_ORDERS,
)
from ..ltwa_parser import parse_ltwa_page
from ..models import LtwaEntry


def _identity[E](record: E) -> E:
    """Pass a record through; the walk's per-record hook."""
    return record


def _validate_ltwa_page_size(*, page_size: int) -> None:
    """Enforce the page sizes the LTWA table documents.

    The table serves only the page sizes of its form; any other value makes
    the Portal answer a page with an error alert and no rows, which would
    look like an empty table.
    """
    if page_size not in LTWA_PAGE_SIZES:
        raise ConfigurationError(
            "page_size must be one of the sizes the table serves "
            f"({' / '.join(map(str, LTWA_PAGE_SIZES))}), got {page_size}."
        )


class LtwaResource:
    """Typed resource for the list of Title Word Abbreviations.

    Reads the HTML table of ``https://portal.issn.org/ltwa``: :meth:`search`
    returns the rows of one page and :meth:`iterate` walks the table. This
    is an HTML scrape of a public page, not a machine-readable API; the
    Portal's own ``/ltwa-export`` CSV route answered 502 on 2026-11-27 and
    is not wrapped. The table carries no total, so ``count`` is not
    supported.
    """

    def __init__(self, client: BaseApiClient) -> None:
        """Store the shared :class:`BaseApiClient` (rate limiting, headers)."""
        self._client = client

    async def search(
        self,
        *,
        query: str | None = None,
        languages: Sequence[str] | None = None,
        page: int = 1,
        page_size: int = DEFAULT_LTWA_PAGE_SIZE,
        sort: str | Sequence[str] | None = None,
    ) -> Page[LtwaEntry]:
        """Fetch one page of Title Word Abbreviations.

        ``query`` filters by word text, ``languages`` takes ISO 639-2 codes
        (for example ``ger`` or ``fra``), and ``sort`` reads ``"word"`` or
        ``"abbreviation"`` with ``:asc`` or ``:desc`` attached
        (``sort="abbreviation:desc"``); a bare field defaults to
        ``word:asc``. ``page_size`` must be one of the sizes the table
        serves (20/30/50/100); any other value answers a page with an error
        alert and no rows, so the client rejects it up front. The table
        carries no total, so ``Page.total`` is ``None``.
        """
        sort_field, sort_order = parse_sort(
            sort,
            fields=LTWA_SORT_FIELDS,
            orders=LTWA_SORT_ORDERS,
            default_field="word",
            default_order="asc",
        )
        _validate_ltwa_page_size(page_size=page_size)
        if page < 1:
            raise ConfigurationError(f"page must be >= 1, got {page}.")
        pairs: list[tuple[str, str | float | None]] = [
            ("page", str(page)),
            ("page_size", str(page_size)),
            ("order", sort_order),
            ("sort", sort_field),
        ]
        if query and query.strip():
            pairs.append(("search", query))
        for value in _sequence(languages):
            if not value or not value.strip():
                raise ConfigurationError("languages values must be non-empty.")
            pairs.append(("languages", value))
        response = await self._client.request(
            "GET", "ltwa", params=httpx.QueryParams(pairs)
        )
        entries = parse_ltwa_page(response.text)
        return Page(
            results=entries,
            total=None,
            next_cursor=None,
            page=page,
            meta={"page_size": page_size, "sort": sort_field, "order": sort_order},
        )

    def iterate(
        self,
        *,
        query: str | None = None,
        languages: Sequence[str] | None = None,
        page_size: int = DEFAULT_LTWA_PAGE_SIZE,
        sort: str | Sequence[str] | None = None,
        limit: int | None = None,
    ) -> AsyncIterator[LtwaEntry]:
        """Iterate over the whole table (or the filtered rows), page by page.

        The page carries no total, so iteration stops on the first page
        without rows. Each page costs one paced request. ``limit=0`` yields
        nothing and sends no request; a negative ``limit`` raises
        :class:`ConfigurationError` before any request.
        """
        if limit is not None and limit < 0:
            raise ConfigurationError(f"limit must be non-negative, got {limit}.")
        return self._walk(
            query=query,
            languages=languages,
            page_size=page_size,
            sort=sort,
            limit=limit,
        )

    async def collect(
        self,
        *,
        query: str | None = None,
        languages: Sequence[str] | None = None,
        page_size: int = DEFAULT_LTWA_PAGE_SIZE,
        sort: str | Sequence[str] | None = None,
        limit: int | None = None,
    ) -> list[LtwaEntry]:
        """Collect ``iterate()`` output into a list, optionally bounded."""
        if limit is not None and limit < 0:
            raise ConfigurationError(f"limit must be non-negative, got {limit}.")
        return [
            entry
            async for entry in self._walk(
                query=query,
                languages=languages,
                page_size=page_size,
                sort=sort,
                limit=limit,
            )
        ]

    async def first(
        self,
        *,
        query: str | None = None,
        languages: Sequence[str] | None = None,
        sort: str | Sequence[str] | None = None,
    ) -> LtwaEntry | None:
        """Return the first row of the filtered table, or ``None``.

        One request for a page of 20 rows, the smallest size the table
        serves.
        """
        page = await self.search(
            query=query,
            languages=languages,
            page_size=DEFAULT_LTWA_PAGE_SIZE,
            sort=sort,
        )
        return page.results[0] if page.results else None

    batch_get = unsupported_operation(
        "batch_get", use="get(); the table has no record route"
    )

    count = unsupported_operation(
        "count", use="iterate() or collect(); the table carries no total"
    )

    def _walk(
        self,
        *,
        query: str | None,
        languages: Sequence[str] | None,
        page_size: int,
        sort: str | Sequence[str] | None,
        limit: int | None,
    ) -> AsyncIterator[LtwaEntry]:
        """Fetch page after page until a page has no rows."""

        async def fetch_page(state: str | None) -> tuple[list[LtwaEntry], str | None]:
            page = int(state or 1)
            result = await self.search(
                query=query,
                languages=languages,
                page=page,
                page_size=page_size,
                sort=sort,
            )
            return result.results, str(page + 1)

        return walk_pages(fetch_page, _identity, start="1", limit=limit)
