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
from bibliofabric._async.resources import _walk_pages
from bibliofabric.exceptions import ConfigurationError, NotFoundError
from bibliofabric.ids import normalize_doi, normalize_ror

from ..dialect import (
    DETAILS_PAGE_SIZE,
    PUBLISHED_PAGE_SIZE,
    SERVERS,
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

    def _walk[M: BaseModel](
        self,
        path_at: Callable[[int], str],
        model: type[M],
        params: Mapping[str, Any] | None = None,
        *,
        limit: int | None = None,
    ) -> AsyncIterator[M]:
        """Walk the route cursor by cursor with the shared page walk."""

        async def fetch_page(state: str | None) -> tuple[list[M], str | None]:
            body, response = await self._fetch(path_at(int(state or 0)), params)
            unwrapper = self._client._unwrapper
            request = attached_request(response)
            records = [
                validate_model(model, record, request=request, response=response)
                for record in unwrapper.results(body)
            ]
            return records, unwrapper.next_cursor(body)

        return _walk_pages(fetch_page, _identity, limit=limit)

    def _iterate[M: BaseModel](
        self,
        path_at: Callable[[int], str],
        model: type[M],
        params: Mapping[str, Any] | None = None,
    ) -> AsyncIterator[M]:
        """Walk the route without a bound."""
        return self._walk(path_at, model, params)

    async def _collect[M: BaseModel](
        self,
        path_at: Callable[[int], str],
        model: type[M],
        params: Mapping[str, Any] | None,
        *,
        limit: int | None,
    ) -> list[M]:
        """Collect one walked route into a list, optionally bounded.

        ``limit=0`` returns an empty list without a request; a negative
        ``limit`` raises ``ConfigurationError``.
        """
        if limit is not None and limit < 0:
            raise ConfigurationError(f"limit must not be negative, got {limit}.")
        return [
            record async for record in self._walk(path_at, model, params, limit=limit)
        ]

    async def _first[M: BaseModel](
        self,
        path: str,
        model: type[M],
        params: Mapping[str, Any] | None = None,
        *,
        page_size: int,
    ) -> M | None:
        """Return the first record of the route at cursor 0, or ``None``."""
        page = await self._page(
            path, model, cursor=0, page_size=page_size, params=params
        )
        return page.results[0] if page.results else None

    async def _count(self, path: str, params: Mapping[str, Any] | None = None) -> int:
        """Return the envelope total of the route at cursor 0.

        The API reports a total on every listing answer; a missing one is a
        broken envelope, not an unknown count.
        """
        body, response = await self._fetch(path, params)
        total = self._client._unwrapper.total(body)
        if total is None:
            raise ConfigurationError(
                f"{type(self).__name__}.count() cannot report a total: the "
                "answer carries none."
            )
        return total

    async def _by_doi_on_servers[M: BaseModel](
        self,
        route: str,
        doi: str,
        model: type[M],
        *,
        server: str | None,
        what: str,
    ) -> list[M]:
        """Return the ``route`` records of ``doi``, on both servers when none is named.

        ``route`` is ``details`` or ``pubs``. bioRxiv and medRxiv share
        the ``10.1101`` prefix, and the wrong server answers HTTP 200 with
        an empty collection, so without a named server bioRxiv is asked
        first and medRxiv when bioRxiv answers nothing. A ``server``
        argument or a content URL names one server, and then only that
        server is asked. A miss on every asked server raises
        ``NotFoundError`` with a message that calls the records ``what``.
        """
        wanted_doi, url_server = _preprint_doi(doi)
        path_doi = _doi(wanted_doi)
        given = server or url_server
        first = server_segment(given or "biorxiv")
        # Ask the other server only when the caller named none.
        segments = [first] if given else [first, *sorted(SERVERS - {first})]
        for segment in segments:
            records = await self._records(
                f"{route}/{segment}/{path_doi}/na/json", model
            )
            if records:
                return records
        known = first if given else " or ".join(segments)
        raise NotFoundError(f"No {known} {what} with DOI {doi!r}.")


def _identity[E](record: E) -> E:
    """Pass a record through; the walk's per-record hook."""
    return record


def _category(category: str | None) -> dict[str, str] | None:
    """Return the ``category`` query parameter (spaces as underscores)."""
    if category is None:
        return None
    wanted = category.strip()
    if not wanted:
        raise ConfigurationError("category must name a subject category, not ''.")
    return {"category": wanted.lower().replace(" ", "_")}


def _check_cursor(cursor: int | str) -> int:
    """Coerce one cursor (the library's ``Page.next_cursor`` is a string)."""
    try:
        value = int(str(cursor).strip())
    except ValueError:
        raise ConfigurationError(
            f"cursor must be a non-negative integer or a cursor string, got {cursor!r}."
        ) from None
    if value < 0:
        raise ConfigurationError(f"cursor must be >= 0, got {cursor}.")
    return value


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
    recognizable``, so decorations and the suffix are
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

    async def by_doi(self, doi: str, *, server: str | None = None) -> list[Preprint]:
        """Return every version of one preprint, oldest first.

        ``doi`` accepts the bare DOI, a ``doi.org`` URL, and the content
        page URL of bioRxiv or medRxiv with its version suffix. A content
        URL names its server, so ``server`` may stay ``None``. Without a
        named server the preprint is looked up on bioRxiv and then on
        medRxiv, because both servers share the ``10.1101`` prefix and the
        wrong server answers HTTP 200 with an empty collection. With a
        named server only that server is asked. A DOI that no asked
        server knows raises :class:`NotFoundError`.
        """
        return await self._by_doi_on_servers(
            "details", doi, Preprint, server=server, what="preprint"
        )

    async def download_jats(
        self,
        preprint: Preprint | str,
        *,
        server: str | None = None,
        version: str | int | None = None,
    ) -> str:
        """Return the JATS XML source of one preprint version as text.

        ``preprint`` accepts a :class:`Preprint` (its ``jatsxml`` URL is
        fetched) or a DOI in the forms :meth:`by_doi` accepts. The DOI form
        resolves the preprint through the ``details`` route first. For the
        DOI form, ``server`` names the server of a bare DOI (without it
        both servers are asked, as :meth:`by_doi` does) and ``version``
        picks one version when the preprint has several, newest by default;
        both arguments are ignored for a
        :class:`Preprint`, which names its own URL and version. Redirects
        are followed, because the content host redirects its
        ``content/early`` paths.

        Raises:
            ConfigurationError: The record carries no usable ``jatsxml``
                URL.
            NotFoundError: The DOI is unknown, or ``version`` names a
                version the API does not report.
        """
        if isinstance(preprint, Preprint):
            record = preprint
        else:
            versions = await self.by_doi(preprint, server=server)
            record = versions[-1]
            if version is not None:
                wanted = str(version)
                for candidate in versions:
                    if candidate.version == wanted:
                        record = candidate
                        break
                else:
                    raise NotFoundError(
                        f"No version {wanted} of preprint {preprint!r}; the "
                        f"API reports versions "
                        f"{[item.version for item in versions]}."
                    )
        url = (record.jatsxml or "").strip()
        if not url or url.lower() in {"na", "n/a"}:
            raise ConfigurationError(
                f"The preprint carries no jatsxml URL "
                f"(DOI {record.doi!r}, version {record.version!r})."
            )
        response = await self._client.request(
            "GET",
            url,
            headers={"Accept": "application/xml"},
            follow_redirects=True,
        )
        return response.text

    async def search(
        self,
        start: date | str,
        end: date | str,
        *,
        server: str | None = None,
        cursor: int | str = 0,
        category: str | None = None,
    ) -> Page[Preprint]:
        """Return one page of the preprint versions posted between two dates.

        ``server`` defaults to ``biorxiv``. ``cursor`` accepts the
        ``page.next_cursor`` value of the previous page. ``category``
        filters by subject category (``cell biology`` or ``cell_biology``).
        """
        path = self._prefix(start, end, server=server)
        cursor_value = _check_cursor(cursor)
        return await self._page(
            f"{path}/{cursor_value}",
            Preprint,
            cursor=cursor_value,
            page_size=DETAILS_PAGE_SIZE,
            params=_category(category),
        )

    def iterate(
        self,
        start: date | str,
        end: date | str,
        *,
        server: str | None = None,
        category: str | None = None,
    ) -> AsyncIterator[Preprint]:
        """Yield every preprint version posted between two dates."""
        prefix = (
            f"details/{server_segment(server or 'biorxiv')}/{date_range(start, end)}"
        )
        return self._iterate(
            lambda cursor: f"{prefix}/{cursor}", Preprint, _category(category)
        )

    async def collect(
        self,
        start: date | str,
        end: date | str,
        *,
        server: str | None = None,
        category: str | None = None,
        limit: int | None = None,
    ) -> list[Preprint]:
        """Collect ``iterate()`` output into a list, optionally bounded."""
        return await self._collect(
            lambda cursor: f"{self._prefix(start, end, server=server)}/{cursor}",
            Preprint,
            _category(category),
            limit=limit,
        )

    async def first(
        self,
        start: date | str,
        end: date | str,
        *,
        server: str | None = None,
        category: str | None = None,
    ) -> Preprint | None:
        """Return the first preprint version posted between two dates."""
        return await self._first(
            f"{self._prefix(start, end, server=server)}/0",
            Preprint,
            _category(category),
            page_size=DETAILS_PAGE_SIZE,
        )

    async def count(
        self,
        start: date | str,
        end: date | str,
        *,
        server: str | None = None,
        category: str | None = None,
    ) -> int:
        """Return the number of preprint versions posted between two dates."""
        return await self._count(
            f"{self._prefix(start, end, server=server)}/0", _category(category)
        )

    def _prefix(self, start: date | str, end: date | str, *, server: str | None) -> str:
        """Return the ``details`` route up to the cursor segment."""
        return f"details/{server_segment(server or 'biorxiv')}/{date_range(start, end)}"

    async def recent(
        self,
        server: str | None = None,
        *,
        posts: int | None = None,
        days: int | None = None,
        category: str | None = None,
    ) -> Page[Preprint]:
        """Return the most recent posts, by count or by days, in one page.

        Pass ``posts`` (the N newest versions) or ``days`` (everything of
        the last N days). ``server`` defaults to ``biorxiv``. These upstream
        forms take no cursor, so the page carries no ``next_cursor``.
        """
        interval = _recent_interval(posts, days)
        return await self._page(
            f"details/{server_segment(server or 'biorxiv')}/{interval}",
            Preprint,
            cursor=0,
            page_size=DETAILS_PAGE_SIZE,
            params=_category(category),
            paged=False,
        )


class PublishedResource(_RoutesResource):
    """Preprints and the journal articles they became (100 records per page)."""

    async def by_doi(
        self, doi: str, *, server: str | None = None
    ) -> list[PublishedArticle]:
        """Return the publication links of one preprint or journal DOI.

        ``doi`` accepts the bare DOI, a ``doi.org`` URL, and the content
        page URL of bioRxiv or medRxiv. Both the preprint DOI and the
        published DOI work. A content URL names its server, so ``server``
        may stay ``None``. Without a named server the links are looked up
        on bioRxiv and then on medRxiv, because both servers share the
        ``10.1101`` prefix and the wrong server answers HTTP 200 with an
        empty collection. With a named server only that server is asked.
        A DOI without a link on every asked server raises
        :class:`NotFoundError`.
        """
        return await self._by_doi_on_servers(
            "pubs", doi, PublishedArticle, server=server, what="publication link"
        )

    async def search(
        self,
        start: date | str,
        end: date | str,
        *,
        server: str | None = None,
        cursor: int | str = 0,
    ) -> Page[PublishedArticle]:
        """Return one page of preprints published as articles between two dates.

        ``server`` defaults to ``biorxiv``; ``cursor`` accepts the
        ``page.next_cursor`` value of the previous page.
        """
        wanted_cursor = _check_cursor(cursor)
        path = (
            f"pubs/{server_segment(server or 'biorxiv')}/{date_range(start, end)}"
            f"/{wanted_cursor}"
        )
        return await self._page(
            path, PublishedArticle, cursor=wanted_cursor, page_size=PUBLISHED_PAGE_SIZE
        )

    def iterate(
        self,
        start: date | str,
        end: date | str,
        *,
        server: str | None = None,
    ) -> AsyncIterator[PublishedArticle]:
        """Yield every preprint published as an article between two dates."""
        prefix = f"pubs/{server_segment(server or 'biorxiv')}/{date_range(start, end)}"
        return self._iterate(lambda cursor: f"{prefix}/{cursor}", PublishedArticle)

    async def collect(
        self,
        start: date | str,
        end: date | str,
        *,
        server: str | None = None,
        limit: int | None = None,
    ) -> list[PublishedArticle]:
        """Collect ``iterate()`` output into a list, optionally bounded."""
        prefix = f"pubs/{server_segment(server or 'biorxiv')}/{date_range(start, end)}"
        return await self._collect(
            lambda cursor: f"{prefix}/{cursor}",
            PublishedArticle,
            None,
            limit=limit,
        )

    async def first(
        self,
        start: date | str,
        end: date | str,
        *,
        server: str | None = None,
    ) -> PublishedArticle | None:
        """Return the first publication link posted between two dates."""
        return await self._first(
            f"pubs/{server_segment(server or 'biorxiv')}/{date_range(start, end)}/0",
            PublishedArticle,
            page_size=PUBLISHED_PAGE_SIZE,
        )

    async def count(
        self,
        start: date | str,
        end: date | str,
        *,
        server: str | None = None,
    ) -> int:
        """Return the number of publication links posted between two dates."""
        return await self._count(
            f"pubs/{server_segment(server or 'biorxiv')}/{date_range(start, end)}/0"
        )

    async def search_by_publisher(
        self, prefix: str, start: date | str, end: date | str, *, cursor: int | str = 0
    ) -> Page[PublishedArticle]:
        """Return one page of bioRxiv preprints published under a DOI prefix.

        ``prefix`` is the publisher DOI prefix, such as ``10.15252``.
        """
        wanted_cursor = _check_cursor(cursor)
        path = (
            f"publisher/{_doi_prefix(prefix)}/{date_range(start, end)}/{wanted_cursor}"
        )
        return await self._page(
            path, PublishedArticle, cursor=wanted_cursor, page_size=PUBLISHED_PAGE_SIZE
        )

    def iterate_by_publisher(
        self, prefix: str, start: date | str, end: date | str
    ) -> AsyncIterator[PublishedArticle]:
        """Yield every bioRxiv preprint published under a DOI prefix."""
        base = f"publisher/{_doi_prefix(prefix)}/{date_range(start, end)}"
        return self._iterate(lambda cursor: f"{base}/{cursor}", PublishedArticle)

    async def search_biorxiv(
        self, start: date | str, end: date | str, *, cursor: int | str = 0
    ) -> Page[PublishedArticle]:
        """Return one page of the ``pub`` route (bioRxiv only, fewer fields)."""
        wanted_cursor = _check_cursor(cursor)
        path = f"pub/{date_range(start, end)}/{wanted_cursor}"
        return await self._page(
            path, PublishedArticle, cursor=wanted_cursor, page_size=PUBLISHED_PAGE_SIZE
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
        ror_id: str,
        start: date | str,
        end: date | str,
        *,
        server: str | None = None,
        cursor: int | str = 0,
        category: str | None = None,
    ) -> Page[Preprint]:
        """Return one page of preprint versions that declare the funder.

        ``server`` defaults to ``biorxiv``.
        """
        wanted_cursor = _check_cursor(cursor)
        path = (
            f"funder/{server_segment(server or 'biorxiv')}/{date_range(start, end)}"
            f"/{_ror(ror_id)}/{wanted_cursor}"
        )
        return await self._page(
            path,
            Preprint,
            cursor=wanted_cursor,
            page_size=PUBLISHED_PAGE_SIZE,
            params=_category(category),
        )

    def iterate(
        self,
        ror_id: str,
        start: date | str,
        end: date | str,
        *,
        server: str | None = None,
        category: str | None = None,
    ) -> AsyncIterator[Preprint]:
        """Yield every preprint version that declares the funder."""
        prefix = (
            f"funder/{server_segment(server or 'biorxiv')}/{date_range(start, end)}"
            f"/{_ror(ror_id)}"
        )
        return self._iterate(
            lambda cursor: f"{prefix}/{cursor}", Preprint, _category(category)
        )

    async def collect(
        self,
        ror_id: str,
        start: date | str,
        end: date | str,
        *,
        server: str | None = None,
        category: str | None = None,
        limit: int | None = None,
    ) -> list[Preprint]:
        """Collect ``iterate()`` output into a list, optionally bounded."""
        prefix = (
            f"funder/{server_segment(server or 'biorxiv')}/{date_range(start, end)}"
            f"/{_ror(ror_id)}"
        )
        return await self._collect(
            lambda cursor: f"{prefix}/{cursor}",
            Preprint,
            _category(category),
            limit=limit,
        )

    async def first(
        self,
        ror_id: str,
        start: date | str,
        end: date | str,
        *,
        server: str | None = None,
        category: str | None = None,
    ) -> Preprint | None:
        """Return the first preprint version that declares the funder."""
        path = (
            f"funder/{server_segment(server or 'biorxiv')}/{date_range(start, end)}"
            f"/{_ror(ror_id)}/0"
        )
        return await self._first(
            path, Preprint, _category(category), page_size=PUBLISHED_PAGE_SIZE
        )

    async def count(
        self,
        ror_id: str,
        start: date | str,
        end: date | str,
        *,
        server: str | None = None,
        category: str | None = None,
    ) -> int:
        """Return the number of preprint versions that declare the funder."""
        path = (
            f"funder/{server_segment(server or 'biorxiv')}/{date_range(start, end)}"
            f"/{_ror(ror_id)}/0"
        )
        return await self._count(path, _category(category))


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
