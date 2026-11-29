"""Client for the Title Word Abbreviation table (``/ltwa``).

The LTWA page renders one table per request; this client fetches the page
and parses it with :func:`bibliofabric.issn.ltwa_parser.parse_ltwa_page`.
"""

from collections.abc import AsyncIterator, Sequence

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.exceptions import ConfigurationError

from ..dialect import (
    DEFAULT_LTWA_PAGE_SIZE,
    LTWA_PAGE_SIZES,
    LTWA_SORT_FIELDS,
    LTWA_SORT_ORDERS,
)
from ..ltwa_parser import parse_ltwa_page
from ..models import LtwaEntry, LtwaPage


def _validate_ltwa_options(*, page_size: int, sort: str, order: str) -> None:
    """Enforce the limits the LTWA table documents.

    The table serves only the page sizes of its form; any other value makes
    the Portal answer a page with an error alert and no rows, which would
    look like an empty table.
    """
    if page_size not in LTWA_PAGE_SIZES:
        raise ConfigurationError(
            "page_size must be one of the sizes the table serves "
            f"({' / '.join(map(str, LTWA_PAGE_SIZES))}), got {page_size}."
        )
    if sort not in LTWA_SORT_FIELDS:
        raise ConfigurationError(
            f"sort accepts {' / '.join(LTWA_SORT_FIELDS)}, got {sort!r}."
        )
    if order not in LTWA_SORT_ORDERS:
        raise ConfigurationError(
            f"order accepts {' / '.join(LTWA_SORT_ORDERS)}, got {order!r}."
        )


def _sequence(values: Sequence[str] | None) -> Sequence[str]:
    """Return ``values`` as a sequence; a bare string counts as one value."""
    if values is None:
        return ()
    if isinstance(values, str):
        return (values,)
    return values


class LtwaResource:
    """Typed client for the list of Title Word Abbreviations.

    Reads the HTML table of ``https://portal.issn.org/ltwa``: :meth:`page`
    returns the rows of one page and :meth:`iterate` walks the table. This
    is an HTML scrape of a public page, not a machine-readable API; the
    Portal's own ``/ltwa-export`` CSV route answered 502 on 2026-11-27 and
    is not wrapped.
    """

    def __init__(self, client: BaseApiClient) -> None:
        """Store the shared :class:`BaseApiClient` (rate limiting, headers)."""
        self._client = client

    async def page(
        self,
        *,
        search: str | None = None,
        languages: Sequence[str] | None = None,
        page: int = 1,
        page_size: int = DEFAULT_LTWA_PAGE_SIZE,
        sort: str = "word",
        order: str = "asc",
    ) -> LtwaPage:
        """Fetch one page of Title Word Abbreviations.

        ``search`` filters by word text, ``languages`` takes ISO 639-2 codes
        (for example ``ger`` or ``fra``), ``sort`` is ``word`` or
        ``abbreviation`` and ``order`` is ``asc`` or ``desc``. ``page_size``
        must be one of the sizes the table serves (20/30/50/100); any other
        value answers a page with an error alert and no rows, so the client
        rejects it up front.
        """
        _validate_ltwa_options(page_size=page_size, sort=sort, order=order)
        if page < 1:
            raise ConfigurationError(f"page must be >= 1, got {page}.")
        pairs: list[tuple[str, str | float | None]] = [
            ("page", str(page)),
            ("page_size", str(page_size)),
            ("order", order),
            ("sort", sort),
        ]
        if search:
            pairs.append(("search", search))
        for value in _sequence(languages):
            if not value or not value.strip():
                raise ConfigurationError("languages values must be non-empty.")
            pairs.append(("languages", value))
        response = await self._client.request(
            "GET", "ltwa", params=httpx.QueryParams(pairs)
        )
        entries = parse_ltwa_page(response.text)
        return LtwaPage(
            entries=entries,
            page=page,
            page_size=page_size,
            search=search,
            languages=list(_sequence(languages)),
            sort=sort,
            order=order,
        )

    def iterate(
        self,
        *,
        search: str | None = None,
        languages: Sequence[str] | None = None,
        page_size: int = DEFAULT_LTWA_PAGE_SIZE,
        sort: str = "word",
        order: str = "asc",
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
        return self._iterate(
            search=search,
            languages=languages,
            page_size=page_size,
            sort=sort,
            order=order,
            limit=limit,
        )

    async def _iterate(
        self,
        *,
        search: str | None,
        languages: Sequence[str] | None,
        page_size: int,
        sort: str,
        order: str,
        limit: int | None,
    ) -> AsyncIterator[LtwaEntry]:
        """Fetch page after page until a page has no rows."""
        if limit == 0:
            return
        seen = 0
        page_number = 1
        while True:
            result = await self.page(
                search=search,
                languages=languages,
                page=page_number,
                page_size=page_size,
                sort=sort,
                order=order,
            )
            if not result.entries:
                return
            for entry in result.entries:
                yield entry
                seen += 1
                if limit is not None and seen >= limit:
                    return
            page_number += 1


__all__ = ["LtwaResource"]
