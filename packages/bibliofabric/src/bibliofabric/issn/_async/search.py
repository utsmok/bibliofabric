"""The Portal HTML search route (``/search``) as the records search view.

The Portal search answers a server-rendered HTML page for every Accept
header and format parameter, so this view fetches the
page and parses it with :func:`bibliofabric.issn.search_parser.parse_search_page`.
The public surface is :class:`bibliofabric.issn.RecordsResource`, which
composes this view for its search verbs.
"""

from collections.abc import AsyncIterator, Sequence
from typing import Any

import httpx

from bibliofabric import BaseApiClient, Page
from bibliofabric._async.resources import _walk_pages
from bibliofabric.exceptions import ConfigurationError

from .._util import _sequence, parse_sort
from ..dialect import (
    DEFAULT_SEARCH_PAGE_SIZE,
    PARTNER_REPOSITORIES,
    SEARCH_PAGE_SIZES,
    SEARCH_SORT_FIELDS,
    SEARCH_SORT_ORDERS,
)
from ..models import SearchHit
from ..search_parser import parse_search_page


def _identity[E](record: E) -> E:
    """Pass a record through; the walk's per-record hook."""
    return record


#: Form parameters that count as a search criterion; ``sort_field``,
#: ``sort_order``, ``fuzzy`` and ``chinese_script`` are not criteria.
_CRITERION_KEYS = frozenset(
    {"search", "partner_repositories", "iso_country", "media", "category"}
)


def _validate_search_options(*, page_size: int) -> None:
    """Enforce the page sizes the Portal search form documents."""
    if page_size not in SEARCH_PAGE_SIZES:
        raise ConfigurationError(
            "page_size must be one of the sizes the search form serves "
            f"({' / '.join(map(str, SEARCH_PAGE_SIZES))}), got {page_size}; "
            "any other value answers a page without a result list."
        )


class _PortalSearchView:
    """The Portal free search over its HTML result pages.

    The rows of one page come from :meth:`search`, the total from the
    ``data-hits`` value, and :meth:`iterate` walks the pages. This is an
    HTML scrape of the public search form, not a machine-readable API; the
    Portal offers no JSON variant of ``/search``.
    """

    def __init__(self, client: BaseApiClient) -> None:
        """Store the shared :class:`BaseApiClient` (rate limiting, headers)."""
        self._client = client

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
        page_size: int = DEFAULT_SEARCH_PAGE_SIZE,
        sort: str | Sequence[str] | None = None,
    ) -> Page[SearchHit]:
        """Fetch one page of search results.

        The parameters mirror the public search form: ``query`` is the
        ``search`` field; ``fuzzy`` and ``chinese_script`` switch the form's
        checkboxes; ``partner_repositories`` takes ``kee``, ``roa`` or
        ``tra``; ``iso_country`` takes ISO 3166-1 alpha-3 codes; ``media``
        takes the medium codes shown in the results (``ta`` for print,
        ``cr`` for online); ``category`` takes ``reg`` for confirmed
        records. ``sort`` reads ``"search score"``, ``"title"``,
        ``"country"`` or ``"issn"``, with ``:asc`` or ``:desc`` attached
        (``sort="title:desc"``). At least one criterion is required:
        ``query`` or one of the ``partner_repositories``, ``iso_country``,
        ``media`` and ``category`` filters; sorting flags alone do not
        search. A bare string for a sequence parameter counts as one value.
        ``page_size`` must be one of the sizes the form serves
        (20/30/50/100); any other value answers a page without a result
        list, so the client rejects it up front.
        """
        sort_field, sort_order = parse_sort(
            sort, fields=SEARCH_SORT_FIELDS, orders=SEARCH_SORT_ORDERS
        )
        _validate_search_options(page_size=page_size)
        params = _build_params(
            query,
            fuzzy=fuzzy,
            chinese_script=chinese_script,
            partner_repositories=partner_repositories,
            iso_country=iso_country,
            media=media,
            category=category,
            page=page,
            page_size=page_size,
            sort_field=sort_field,
            sort_order=sort_order,
        )
        if not any(key in _CRITERION_KEYS for key, _ in params):
            raise ConfigurationError("Search requires a query or at least one filter.")
        if page < 1:
            raise ConfigurationError(f"page must be >= 1, got {page}.")
        response = await self._client.request(
            "GET", "search", params=httpx.QueryParams(params)
        )
        hits, total = parse_search_page(response.text, response=response)
        return Page(
            results=hits,
            total=total,
            next_cursor=None,
            page=page,
            meta={"page_size": page_size},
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
        page_size: int = DEFAULT_SEARCH_PAGE_SIZE,
        sort: str | Sequence[str] | None = None,
        limit: int | None = None,
    ) -> AsyncIterator[SearchHit]:
        """Iterate over all hits of the search, page by page.

        Stops at ``limit`` hits, on an empty page, or when ``total`` results
        were seen. Each page costs one paced request. ``limit=0`` yields
        nothing and sends no request; a negative ``limit`` raises
        :class:`ConfigurationError` before any request.
        """
        if limit is not None and limit < 0:
            raise ConfigurationError(f"limit must be non-negative, got {limit}.")
        return self._walk(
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
        page_size: int = DEFAULT_SEARCH_PAGE_SIZE,
        sort: str | Sequence[str] | None = None,
        limit: int | None = None,
    ) -> list[SearchHit]:
        """Collect ``iterate()`` output into a list, optionally bounded."""
        if limit is not None and limit < 0:
            raise ConfigurationError(f"limit must be non-negative, got {limit}.")
        return [
            hit
            async for hit in self._walk(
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
        ]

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
        page = await self.search(
            query,
            fuzzy=fuzzy,
            chinese_script=chinese_script,
            partner_repositories=partner_repositories,
            iso_country=iso_country,
            media=media,
            category=category,
            page_size=DEFAULT_SEARCH_PAGE_SIZE,
            sort=sort,
        )
        return page.results[0] if page.results else None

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
        """Return the ``data-hits`` total of the search."""
        page = await self.search(
            query,
            fuzzy=fuzzy,
            chinese_script=chinese_script,
            partner_repositories=partner_repositories,
            iso_country=iso_country,
            media=media,
            category=category,
        )
        if page.total is None:
            raise ConfigurationError(
                f"{type(self).__name__}.count() cannot report a total: the "
                "unwrapper returned none for this API. Assign "
                'count = unsupported_operation("count") to opt out.'
            )
        return page.total

    def _walk(
        self,
        query: str | None,
        *,
        fuzzy: bool,
        chinese_script: bool,
        partner_repositories: Sequence[str] | None,
        iso_country: Sequence[str] | None,
        media: Sequence[str] | None,
        category: Sequence[str] | None,
        page_size: int,
        sort: str | Sequence[str] | None,
        limit: int | None,
    ) -> AsyncIterator[SearchHit]:
        """Fetch page after page until a stop condition holds."""

        async def fetch_page(state: str | None) -> tuple[list[SearchHit], str | None]:
            page = int(state or 1)
            result = await self.search(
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
            following = None
            if result.total is not None and page * page_size < result.total:
                following = str(page + 1)
            return result.results, following

        return _walk_pages(fetch_page, _identity, start="1", limit=limit)


def _build_params(
    query: str | None,
    *,
    fuzzy: bool,
    chinese_script: bool,
    partner_repositories: Sequence[str] | None,
    iso_country: Sequence[str] | None,
    media: Sequence[str] | None,
    category: Sequence[str] | None,
    page: int,
    page_size: int,
    sort_field: str | None,
    sort_order: str | None,
) -> list[tuple[str, Any]]:
    """Build the form parameters; repeated keys repeat the query key."""
    pairs: list[tuple[str, Any]] = []
    if query and query.strip():
        pairs.append(("search", query))
    if fuzzy:
        pairs.append(("fuzzy", "True"))
    if chinese_script:
        pairs.append(("chinese_script", "True"))
    for value in _sequence(partner_repositories):
        if value not in PARTNER_REPOSITORIES:
            raise ConfigurationError(
                f"partner_repositories accepts {' / '.join(sorted(PARTNER_REPOSITORIES))}, "
                f"got {value!r}."
            )
        pairs.append(("partner_repositories", value))
    for key, values in (
        ("iso_country", iso_country),
        ("media", media),
        ("category", category),
    ):
        for value in _sequence(values):
            if not value or not value.strip():
                raise ConfigurationError(f"{key} values must be non-empty.")
            pairs.append((key, value))
    if sort_field is not None:
        pairs.append(("sort_field", sort_field))
    if sort_order is not None:
        pairs.append(("sort_order", sort_order))
    pairs.append(("page", page))
    pairs.append(("page_size", page_size))
    return pairs
