"""Resource clients for the routes of ``api.biorxiv.org``.

Every list route pages by a cursor in the path (the record offset) with a
fixed page size: 30 on ``details``, 100 elsewhere. The clients take date
ranges, build the path, and follow ``cursor + count`` until ``total``. The
recent forms (``details/{server}/{N}`` or ``{N}d``, and ``pub/{N}`` or
``pub/{N}d``) take no cursor upstream; ``recent()`` returns that single
page.
"""

import re
from collections.abc import AsyncIterator, Callable, Mapping
from datetime import date
from typing import Any
from urllib.parse import quote

import httpx
from pydantic import BaseModel

from bibliofabric import BaseApiClient, Page, attached_request, validate_model
from bibliofabric.exceptions import ConfigurationError, NotFoundError
from bibliofabric.ids import normalize_doi, normalize_ror

from ..dialect import (
    DETAILS_PAGE_SIZE,
    PUBLISHED_PAGE_SIZE,
    STATISTICS_INTERVALS,
    date_range,
    server_segment,
)
from ..models import (
    ContentStatistic,
    Preprint,
    PublishedArticle,
    UsageStatistic,
)
from ..unwrapper import check_status

_DOI_PREFIX = re.compile(r"10\.\d{4,9}")

#: The content page of a preprint; the rest of the path carries the DOI with
#: page-suffix decorations and an optional version.
_RXIV_URL = re.compile(
    r"^https?://(?:www\.)?(?P<server>biorxiv|medrxiv)\.org/content/(?P<rest>10\.\S+)",
    re.IGNORECASE,
)


class _RoutesResource:
    """Shared request, paging, and validation helpers."""

    def __init__(self, client: BaseApiClient) -> None:
        self._client = client

    async def _fetch(
        self, path: str, params: Mapping[str, Any] | None = None
    ) -> tuple[Any, httpx.Response]:
        response = await self._client.request("GET", path, params=params)
        body = self._client._parse_body(response)
        check_status(body, response=response)
        return body, response

    async def _records[M: BaseModel](
        self, path: str, model: type[M], params: Mapping[str, Any] | None = None
    ) -> list[M]:
        body, response = await self._fetch(path, params)
        request = attached_request(response)
        return [
            validate_model(model, record, request=request, response=response)
            for record in self._client._unwrapper.results(body)
        ]

    async def _page[M: BaseModel](
        self,
        path: str,
        model: type[M],
        *,
        cursor: int,
        page_size: int,
        params: Mapping[str, Any] | None = None,
        paged: bool = True,
    ) -> Page[M]:
        body, response = await self._fetch(path, params)
        unwrapper = self._client._unwrapper
        request = attached_request(response)
        return Page(
            results=[
                validate_model(model, record, request=request, response=response)
                for record in unwrapper.results(body)
            ],
            total=unwrapper.total(body),
            next_cursor=unwrapper.next_cursor(body) if paged else None,
            page=cursor // page_size + 1,
            meta=unwrapper.meta(body),
        )

    async def _iterate[M: BaseModel](
        self,
        path_at: Callable[[int], str],
        model: type[M],
        params: Mapping[str, Any] | None = None,
    ) -> AsyncIterator[M]:
        cursor: int | None = 0
        while cursor is not None:
            body, response = await self._fetch(path_at(cursor), params)
            unwrapper = self._client._unwrapper
            request = attached_request(response)
            for record in unwrapper.results(body):
                yield validate_model(model, record, request=request, response=response)
            following = unwrapper.next_cursor(body)
            cursor = int(following) if following is not None else None

    async def _collect[M: BaseModel](
        self, records: AsyncIterator[M], *, limit: int | None
    ) -> list[M]:
        """Collect ``iterate()`` output into a list, optionally bounded.

        ``limit=0`` returns an empty list without a request; a negative
        ``limit`` raises ``ConfigurationError``.
        """
        if limit is not None and limit < 0:
            raise ConfigurationError(f"limit must not be negative, got {limit}.")
        collected: list[M] = []
        if limit == 0:
            return collected
        async for record in records:
            collected.append(record)
            if limit is not None and len(collected) >= limit:
                break
        return collected


def _category(category: str | None) -> dict[str, str] | None:
    """Return the ``category`` query parameter (spaces as underscores)."""
    if category is None:
        return None
    wanted = category.strip()
    if not wanted:
        raise ConfigurationError("category must name a subject category, not ''.")
    return {"category": wanted.lower().replace(" ", "_")}


def _check_cursor(cursor: int) -> int:
    if cursor < 0:
        raise ConfigurationError(f"cursor must be >= 0, got {cursor}.")
    return cursor


def _recent_interval(posts: int | None, days: int | None) -> str:
    """Return the recent-posts path segment for exactly one of posts or days.

    ``posts`` answers as ``N``, ``days`` as ``Nd``; both upstream forms
    answer in one page and take no cursor.
    """
    if (posts is None) == (days is None):
        raise ConfigurationError("Pass exactly one of posts and days.")
    amount = posts if posts is not None else days
    if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0:
        raise ConfigurationError("posts and days must be positive whole numbers.")
    return f"{amount}" if posts is not None else f"{amount}d"


def _doi(doi: str) -> str:
    """Normalize and path-escape one DOI (the API rejects unescaped ``()``)."""
    wanted = normalize_doi(doi)
    if not wanted:
        raise ConfigurationError(f"doi must be a DOI, got {doi!r}.")
    return quote(wanted, safe="/")


def _preprint_doi(value: str) -> tuple[str, str | None]:
    """Return the bare DOI and the server a preprint page URL names.

    The content pages (``https://www.biorxiv.org/content/10.1101/...v1``,
    ``...v1.full``, ``...full.pdf``) carry the DOI with page decorations and
    a version suffix. The API answers a version-suffixed DOI with ``DOI not
    recognizable`` (verified 2026-11-29), so decorations and the suffix are
    stripped here. ``doi.org`` URLs pass through
    :func:`bibliofabric.ids.normalize_doi` in the callers.
    """
    value = value.strip().partition("#")[0].partition("?")[0]
    match = _RXIV_URL.match(value)
    if match is None:
        return value, None
    doi = match.group("rest").rstrip("/")
    doi = re.sub(r"\.(?:full(?:\.pdf|\.xml)?|pdf|abstract)$", "", doi)
    doi = re.sub(r"v\d+$", "", doi)
    return doi, match.group("server").lower()


def _ror(ror_id: str) -> str:
    """Normalize one ROR id or raise for an empty one."""
    wanted = normalize_ror(ror_id)
    if not wanted:
        raise ConfigurationError(f"ror_id must be a ROR id, got {ror_id!r}.")
    return wanted


class DetailsResource(_RoutesResource):
    """Preprint metadata from the ``details`` routes (30 records per page)."""

    async def get(self, doi: str, *, server: str | None = None) -> list[Preprint]:
        """Return every version of one preprint, oldest first.

        ``doi`` accepts the bare DOI, a ``doi.org`` URL, and the content
        page URL of bioRxiv or medRxiv with its version suffix. A content
        URL names its server, so ``server`` may stay ``None``; without one,
        the preprint is looked up on bioRxiv. An unknown DOI raises
        :class:`NotFoundError`.
        """
        wanted_doi, url_server = _preprint_doi(doi)
        wanted_server = server or url_server or "biorxiv"
        segment = server_segment(wanted_server)
        versions = await self._records(
            f"details/{segment}/{_doi(wanted_doi)}/na/json", Preprint
        )
        if not versions:
            raise NotFoundError(f"No {segment} preprint with DOI {doi!r}.")
        return versions

    async def search(
        self,
        server: str,
        start: date | str,
        end: date | str,
        *,
        cursor: int = 0,
        category: str | None = None,
    ) -> Page[Preprint]:
        """Return one page of the preprint versions posted between two dates.

        ``category`` filters by subject category (``cell biology`` or
        ``cell_biology``). ``page.next_cursor`` is the next offset.
        """
        path = (
            f"details/{server_segment(server)}/{date_range(start, end)}"
            f"/{_check_cursor(cursor)}"
        )
        return await self._page(
            path,
            Preprint,
            cursor=cursor,
            page_size=DETAILS_PAGE_SIZE,
            params=_category(category),
        )

    def iterate(
        self,
        server: str,
        start: date | str,
        end: date | str,
        *,
        category: str | None = None,
    ) -> AsyncIterator[Preprint]:
        """Yield every preprint version posted between two dates."""
        prefix = f"details/{server_segment(server)}/{date_range(start, end)}"
        return self._iterate(
            lambda cursor: f"{prefix}/{cursor}", Preprint, _category(category)
        )

    async def collect(
        self,
        server: str,
        start: date | str,
        end: date | str,
        *,
        category: str | None = None,
        limit: int | None = None,
    ) -> list[Preprint]:
        """Collect ``iterate()`` output into a list, optionally bounded."""
        return await self._collect(
            self.iterate(server, start, end, category=category), limit=limit
        )

    async def recent(
        self,
        server: str,
        *,
        posts: int | None = None,
        days: int | None = None,
        category: str | None = None,
    ) -> Page[Preprint]:
        """Return the most recent posts, by count or by days, in one page.

        Pass ``posts`` (the N newest versions) or ``days`` (everything of
        the last N days). These upstream forms take no cursor, so the page
        carries no ``next_cursor``.
        """
        interval = _recent_interval(posts, days)
        return await self._page(
            f"details/{server_segment(server)}/{interval}",
            Preprint,
            cursor=0,
            page_size=DETAILS_PAGE_SIZE,
            params=_category(category),
            paged=False,
        )


class PublishedResource(_RoutesResource):
    """Preprints and the journal articles they became (100 records per page)."""

    async def get(
        self, doi: str, *, server: str | None = None
    ) -> list[PublishedArticle]:
        """Return the publication links of one preprint or journal DOI.

        ``doi`` accepts the bare DOI, a ``doi.org`` URL, and the content
        page URL of bioRxiv or medRxiv. Both the preprint DOI and the
        published DOI work. A content URL names its server, so ``server``
        may stay ``None``; without one, the DOI is looked up on bioRxiv.
        A DOI without a link raises :class:`NotFoundError`.
        """
        wanted_doi, url_server = _preprint_doi(doi)
        wanted_server = server or url_server or "biorxiv"
        segment = server_segment(wanted_server)
        links = await self._records(
            f"pubs/{segment}/{_doi(wanted_doi)}/na/json", PublishedArticle
        )
        if not links:
            raise NotFoundError(f"No {segment} publication link for DOI {doi!r}.")
        return links

    async def search(
        self, server: str, start: date | str, end: date | str, *, cursor: int = 0
    ) -> Page[PublishedArticle]:
        """Return one page of preprints published as articles between two dates."""
        path = (
            f"pubs/{server_segment(server)}/{date_range(start, end)}"
            f"/{_check_cursor(cursor)}"
        )
        return await self._page(
            path, PublishedArticle, cursor=cursor, page_size=PUBLISHED_PAGE_SIZE
        )

    def iterate(
        self, server: str, start: date | str, end: date | str
    ) -> AsyncIterator[PublishedArticle]:
        """Yield every preprint published as an article between two dates."""
        prefix = f"pubs/{server_segment(server)}/{date_range(start, end)}"
        return self._iterate(lambda cursor: f"{prefix}/{cursor}", PublishedArticle)

    async def collect(
        self,
        server: str,
        start: date | str,
        end: date | str,
        *,
        limit: int | None = None,
    ) -> list[PublishedArticle]:
        """Collect ``iterate()`` output into a list, optionally bounded."""
        return await self._collect(self.iterate(server, start, end), limit=limit)

    async def by_publisher(
        self, prefix: str, start: date | str, end: date | str, *, cursor: int = 0
    ) -> Page[PublishedArticle]:
        """Return one page of bioRxiv preprints published under a DOI prefix.

        ``prefix`` is the publisher DOI prefix, such as ``10.15252``.
        """
        path = (
            f"publisher/{_doi_prefix(prefix)}/{date_range(start, end)}"
            f"/{_check_cursor(cursor)}"
        )
        return await self._page(
            path, PublishedArticle, cursor=cursor, page_size=PUBLISHED_PAGE_SIZE
        )

    def iterate_by_publisher(
        self, prefix: str, start: date | str, end: date | str
    ) -> AsyncIterator[PublishedArticle]:
        """Yield every bioRxiv preprint published under a DOI prefix."""
        base = f"publisher/{_doi_prefix(prefix)}/{date_range(start, end)}"
        return self._iterate(lambda cursor: f"{base}/{cursor}", PublishedArticle)

    async def biorxiv(
        self, start: date | str, end: date | str, *, cursor: int = 0
    ) -> Page[PublishedArticle]:
        """Return one page of the ``pub`` route (bioRxiv only, fewer fields)."""
        path = f"pub/{date_range(start, end)}/{_check_cursor(cursor)}"
        return await self._page(
            path, PublishedArticle, cursor=cursor, page_size=PUBLISHED_PAGE_SIZE
        )

    def iterate_biorxiv(
        self, start: date | str, end: date | str
    ) -> AsyncIterator[PublishedArticle]:
        """Yield every bioRxiv preprint published as an article between two dates."""
        prefix = f"pub/{date_range(start, end)}"
        return self._iterate(lambda cursor: f"{prefix}/{cursor}", PublishedArticle)

    async def recent(
        self,
        *,
        posts: int | None = None,
        days: int | None = None,
    ) -> Page[PublishedArticle]:
        """Return the most recently published bioRxiv articles, in one page.

        Pass ``posts`` (the N newest articles) or ``days`` (the articles of
        the last N days). These upstream forms of the ``pub`` route take no
        cursor, so the page carries no ``next_cursor``.
        """
        interval = _recent_interval(posts, days)
        return await self._page(
            f"pub/{interval}",
            PublishedArticle,
            cursor=0,
            page_size=PUBLISHED_PAGE_SIZE,
            paged=False,
        )


def _doi_prefix(prefix: str) -> str:
    wanted = prefix.strip().rstrip("/")
    if not _DOI_PREFIX.fullmatch(wanted):
        raise ConfigurationError(f"{prefix!r} is not a DOI prefix such as 10.15252.")
    return wanted


class FundersResource(_RoutesResource):
    """Preprints with a funding declaration of one funder (100 per page).

    The funder is a ROR id; the route covers posts from 2025-04-10 on, when
    the submission system began to record funders.
    """

    async def search(
        self,
        server: str,
        ror_id: str,
        start: date | str,
        end: date | str,
        *,
        cursor: int = 0,
        category: str | None = None,
    ) -> Page[Preprint]:
        """Return one page of preprint versions that declare the funder."""
        path = (
            f"funder/{server_segment(server)}/{date_range(start, end)}"
            f"/{_ror(ror_id)}/{_check_cursor(cursor)}"
        )
        return await self._page(
            path,
            Preprint,
            cursor=cursor,
            page_size=PUBLISHED_PAGE_SIZE,
            params=_category(category),
        )

    def iterate(
        self,
        server: str,
        ror_id: str,
        start: date | str,
        end: date | str,
        *,
        category: str | None = None,
    ) -> AsyncIterator[Preprint]:
        """Yield every preprint version that declares the funder."""
        prefix = (
            f"funder/{server_segment(server)}/{date_range(start, end)}/{_ror(ror_id)}"
        )
        return self._iterate(
            lambda cursor: f"{prefix}/{cursor}", Preprint, _category(category)
        )

    async def collect(
        self,
        server: str,
        ror_id: str,
        start: date | str,
        end: date | str,
        *,
        category: str | None = None,
        limit: int | None = None,
    ) -> list[Preprint]:
        """Collect ``iterate()`` output into a list, optionally bounded."""
        return await self._collect(
            self.iterate(server, ror_id, start, end, category=category), limit=limit
        )


class StatisticsResource(_RoutesResource):
    """Content and usage statistics per month (``m``) or year (``y``)."""

    async def content(self, interval: str = "m") -> list[ContentStatistic]:
        """Return new and revised bioRxiv papers per month or year."""
        return await self._records(f"sum/{_interval(interval)}", ContentStatistic)

    async def usage(self, server: str, interval: str = "m") -> list[UsageStatistic]:
        """Return abstract views, full text views, and PDF downloads."""
        return await self._records(
            f"usage/{_interval(interval)}/{server_segment(server)}", UsageStatistic
        )


def _interval(interval: str) -> str:
    if interval not in STATISTICS_INTERVALS:
        raise ConfigurationError("interval must be 'm' (monthly) or 'y' (yearly).")
    return interval


__all__ = [
    "DetailsResource",
    "FundersResource",
    "PublishedResource",
    "StatisticsResource",
]
