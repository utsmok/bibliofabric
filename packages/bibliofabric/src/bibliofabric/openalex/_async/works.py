"""Client for the OpenAlex works endpoint.

The full-text helpers follow fetchpdf: ``oa_pdf_urls`` ranks the copies of
a work like ``_collect_openalex_pdf_urls`` does, and
``paid_pdf_availability`` and ``buy_content_pdf`` follow ``find_available``
and ``download_pdf``.

Ported from fetchpdf fetchpdf/openalex_content.py (MIT License, Copyright 2026 Dan Elton).
Ported from fetchpdf fetchpdf/fetchpdf.py (MIT License, Copyright 2026 Dan Elton).
"""

from collections.abc import Mapping, Sequence
from typing import (
    TYPE_CHECKING,
    Any,
    Literal,
    TypedDict,
    Unpack,
    cast,
    override,
)

from pydantic import BaseModel

from bibliofabric import OnError, validate_model
from bibliofabric.auth import QueryParameterAuth
from bibliofabric.exceptions import APIError, ConfigurationError, ValidationError
from bibliofabric.paging import Page

from ..dialect import (
    MAX_OR_VALUES,
    OPENALEX_CONTENT_BASE_URL,
    PAID_PDF_BATCH_SIZE,
)
from ..models import Location, PaidPdfAvailability, ReferenceLine, Work
from .dialect import OpenAlexResource, _dump_filters, _response_request

if TYPE_CHECKING:
    from .client import OpenAlexClient

VALID_CORPUS_VALUES = ("core", "expansion", "all")
SEARCH_SCOPES = (
    "title",
    "title_and_abstract",
    "title_abstract_keywords",
    "exact",
    "semantic",
)

#: Work fields that answer whether OpenAlex sells a PDF of a work.
PAID_PDF_SELECT = ("id", "doi", "type", "has_content", "primary_location")

_VERSION_RANK = {"publishedversion": 0, "acceptedversion": 1, "submittedversion": 2}


def _pdf_rank(location: Location) -> tuple[int, int, int]:
    """Sort key for the PDF of one location: open access, published version, repository."""
    source = location.source
    return (
        0 if location.is_oa else 1,
        _VERSION_RANK.get((location.version or "").lower(), 3),
        0 if source is not None and source.type == "repository" else 1,
    )


def _journal(work: Work) -> str | None:
    """Return the display name of a work's primary source, or ``None``."""
    location = work.primary_location
    if location is None or location.source is None:
        return None
    return location.source.display_name


def _merge_works_params(
    params: Mapping[str, Any] | None,
    *,
    corpus: Literal["core", "expansion", "all"] | None = None,
    include_parts: bool | None = None,
    include_pulled: bool | None = None,
    rerank: bool = False,
) -> dict[str, Any] | None:
    """Validate works-only query controls and merge them into ``params``."""
    extra = dict(params or {})
    if corpus is not None:
        if corpus not in VALID_CORPUS_VALUES:
            raise ConfigurationError(
                f"corpus must be one of {VALID_CORPUS_VALUES}, got {corpus!r}."
            )
        extra["corpus"] = corpus
    if include_parts is not None:
        extra["include_parts"] = str(include_parts).lower()
    if include_pulled is not None:
        extra["include_pulled"] = str(include_pulled).lower()
    if rerank:
        extra["rerank"] = "true"
    return extra or None


class _WorksSearchKwargs(TypedDict, total=False):
    """Keyword arguments mirroring :meth:`WorksResource.search`."""

    sort: str | Sequence[str] | None
    select: Sequence[str] | None
    page: int | None
    page_size: int | None
    cursor: str | None
    corpus: Literal["core", "expansion", "all"] | None
    include_parts: bool | None
    include_pulled: bool | None
    rerank: bool
    on_error: OnError
    failures: list[ValidationError] | None


class WorksResource(OpenAlexResource[Work]):
    """Client for the ``/works`` endpoint.

    Adds the works-only query features: ``corpus``/``include_pulled``/
    ``include_parts``, corpus-aware ``sample()``, the scoped ``search.*``
    parameters, DOI-based batch retrieval, and the full-text helpers
    ``oa_pdf_urls``, ``paid_pdf_availability``, and ``buy_content_pdf``.
    """

    path = "works"
    model = Work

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
        corpus: Literal["core", "expansion", "all"] | None = None,
        include_parts: bool | None = None,
        include_pulled: bool | None = None,
        rerank: bool = False,
    ) -> Page[Work]:
        """Search works; accepts the works-only corpus controls.

        ``corpus`` selects which works answer: ``core`` (default upstream)
        excludes pulled works and components, ``expansion`` is the
        expansion set, ``all`` is everything. ``include_parts``/``include_pulled``
        re-add those subsets to ``core``. From OpenAlex's announced
        2026-12-07 change, the pieces ``core`` hides are works whose only
        part-of links are ``component`` or ``data-series``. Note that a ``is_pulled``/``is_retracted``
        filter re-includes pulled works on its own.

        ``rerank=True`` reorders the top 100 of a relevance-sorted search
        (costs 10 extra credits and requires the relevance sort a ``query``
        gives you); ``page.meta["reranked"]`` reports whether it applied, and
        when it did not, ``page.meta["rerank_reason"]`` says why (for example
        ``"search_busy"``).
        """
        extra = _merge_works_params(
            params,
            corpus=corpus,
            include_parts=include_parts,
            include_pulled=include_pulled,
            rerank=rerank,
        )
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
            params=extra,
        )

    async def search_scoped(
        self,
        query: str,
        *,
        scope: Literal[
            "title",
            "title_and_abstract",
            "title_abstract_keywords",
            "exact",
            "semantic",
        ] = "title_and_abstract",
        filters: BaseModel | Mapping[str, Any] | None = None,
        params: Mapping[str, Any] | None = None,
        **kwargs: Unpack[_WorksSearchKwargs],
    ) -> Page[Work]:
        """Search works under one scoped ``search.*`` parameter.

        Scopes: ``title``, ``title_and_abstract``, ``title_abstract_keywords``,
        ``exact`` (supports wildcards and proximity operators), and
        ``semantic`` (embedding search; max 50 results, 1 request/second, and
        only its whitelisted filters combine). Only one search parameter is
        allowed per request; a search costs 10 credits.
        """
        if scope not in SEARCH_SCOPES:
            raise ConfigurationError(
                f"scope must be one of {SEARCH_SCOPES}, got {scope!r}."
            )
        merged = {**(params or {}), f"search.{scope}": query}
        return await self.search(filters, params=merged, **kwargs)

    @override
    async def sample(
        self,
        sample_size: int = 100,
        *,
        seed: int | None = None,
        filters: BaseModel | Mapping[str, Any] | None = None,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
        corpus: Literal["core", "expansion", "all"] | None = None,
        include_parts: bool | None = None,
        include_pulled: bool | None = None,
        rerank: bool = False,
    ) -> Page[Work]:
        """Return a random sample of up to ``sample_size`` works (max 10,000).

        Pass ``seed`` for reproducibility, and works-only ``corpus`` /
        ``include_parts`` / ``include_pulled`` / ``rerank`` controls.
        ``Page.total`` reports the sample size, not the size of the filtered
        corpus.
        """
        merged = _merge_works_params(
            params,
            corpus=corpus,
            include_parts=include_parts,
            include_pulled=include_pulled,
            rerank=rerank,
        )
        return await super().sample(
            sample_size,
            seed=seed,
            filters=filters,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=merged,
        )

    async def batch_get_by_doi(
        self, dois: Sequence[str], *, batch_size: int | None = None
    ) -> dict[str, Work]:
        """Fetch works by DOI, batched as pipe-joined OR filters.

        DOIs are normalized (URL prefixes stripped, lowercased) and split
        into chunks of ``batch_size`` (default 100, the OpenAlex OR cap).
        Returns ``{normalized doi: Work}``; DOIs not found are absent.
        """
        return await self.batch_get(dois, field="doi", batch_size=batch_size)

    async def oa_pdf_urls(self, doi_or_id: str) -> list[str]:
        """Return the PDF URLs of a work's copies, best candidate first.

        Open-access locations (``is_oa``) come before the rest, the
        published version of record (``version="publishedVersion"``) before
        accepted and submitted versions, repository hosts before other
        hosts, and copies that tie keep the order ``best_oa_location``,
        ``primary_location``, then ``locations`` as the API lists them.
        Locations without a ``pdf_url`` are left out, and a URL that
        several copies share keeps its first position. The closed copies at
        the end usually need a subscription. OpenAlex's own paid PDF copies
        (``content_urls.pdf``) are not included; :meth:`paid_pdf_availability`
        and :meth:`buy_content_pdf` cover those.
        """
        work = await self.get(doi_or_id)
        pdfs = [
            (location, location.pdf_url)
            for location in (
                work.best_oa_location,
                work.primary_location,
                *work.locations,
            )
            if location is not None and location.pdf_url is not None
        ]
        # The sort is stable, so copies with the same key keep the order above.
        pdfs.sort(key=lambda entry: _pdf_rank(entry[0]))
        return list(dict.fromkeys(url for _, url in pdfs))

    async def paid_pdf_availability(
        self, dois: Sequence[str]
    ) -> list[PaidPdfAvailability]:
        """Ask which of many DOIs OpenAlex sells a PDF for.

        Sends ``filter=doi:a|b|c`` with ``select=id,doi,type,has_content,
        primary_location``, 50 DOIs per request, requested concurrently.
        Each request costs one list call of the key's budget. A DOI OpenAlex
        does not know is absent from the answer, so index the list by
        ``doi``. Every record is reported whatever its ``type``: leave out
        the types that are not papers (supplements, datasets, front matter)
        before you buy. A DOI that OpenAlex lists under two works reports
        the record that comes last in the answer.
        """
        works = await self.batch_get(
            dois,
            field="doi",
            select=PAID_PDF_SELECT,
            batch_size=PAID_PDF_BATCH_SIZE,
            # A DOI listed under two works must not push a record off the page.
            params={"per_page": MAX_OR_VALUES},
        )
        return [
            PaidPdfAvailability(
                id=work.id,
                doi=doi,
                type=work.type,
                journal=_journal(work),
                has_content=None if work.has_content is None else work.has_content.pdf,
            )
            for doi, work in works.items()
        ]

    async def buy_content_pdf(
        self, work_id: str, *, api_key: str | None = None
    ) -> bytes:
        """Buy one PDF from OpenAlex's content API and return its bytes.

        Each successful call spends one ``content`` download of the key's
        budget (USD 0.01 when fetchpdf checked on 2026-12-05; read the live
        price from ``client.rate_limit()``). OpenAlex answers a request it
        cannot serve with a 4xx or 5xx, which costs nothing. A 429 whose
        reason is ``daily_budget`` means the key has nothing left today, and
        the client does not retry it.

        ``work_id`` is the OpenAlex work id (``W2741809807``, with or
        without the ``https://openalex.org/`` prefix), never a DOI: the
        content endpoint does not resolve DOIs, so a DOI raises
        :class:`ConfigurationError` before any request. The key travels as
        the ``api_key`` query parameter, because the endpoint reads no
        header: the call uses the key of the client (``OPENALEX_API_KEY`` or
        ``OpenAlexClient(api_key=...)``) unless you pass ``api_key``. A
        client on the default query scheme sends its own key with every
        request, and that key would replace a different one, so such a
        client rejects an ``api_key`` other than its own. Pass ``api_key``
        with a keyless client or one on the bearer scheme. A body that does
        not start with ``%PDF`` raises :class:`APIError`. With caching on, a
        second call for the same work is served from the cache and costs
        nothing.
        """
        normalized = self._normalize_id(work_id)
        if not (normalized.startswith("W") and normalized[1:].isdigit()):
            raise ConfigurationError(
                "buy_content_pdf takes an OpenAlex work id such as "
                f"'W2741809807', got {work_id!r}. Look a DOI up with get() "
                "first and pass the id of the work."
            )
        client = cast("OpenAlexClient", self._client)
        key = api_key if api_key is not None else client._api_key
        if not key:
            raise ConfigurationError(
                "buy_content_pdf needs an OpenAlex API key, because each call "
                "spends the key's budget. Pass api_key= or build the client "
                "with a key (OPENALEX_API_KEY or OpenAlexClient(api_key=...))."
            )
        if isinstance(client._auth, QueryParameterAuth) and key != client._api_key:
            # The client's auth merges its own api_key into every request and
            # replaces a value of the same name, so this key would never be sent.
            raise ConfigurationError(
                "This client sends its own key as the api_key query parameter, "
                "which would replace the api_key passed to buy_content_pdf. To "
                "spend that key's budget, pass it to a client that sends no "
                'api_key parameter (OpenAlexClient(api_key="") or '
                'auth_scheme="bearer").'
            )
        response = await self._client.request(
            "GET",
            f"{OPENALEX_CONTENT_BASE_URL}/works/{normalized}.pdf",
            params={"api_key": key},
        )
        if not response.content.startswith(b"%PDF"):
            raise APIError(
                "OpenAlex's content endpoint answered with something other "
                f"than a PDF (content-type "
                f"{response.headers.get('content-type')!r}).",
                response=response,
                redacted_query_params=self._client._redacted_query_params,
            )
        return response.content

    async def citing(
        self,
        work_id: str,
        *,
        limit: int = 100,
        filters: BaseModel | Mapping[str, Any] | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
    ) -> list[Work]:
        """Collect works that cite ``work_id``, bounded by ``limit``.

        Streams cursor pages until ``limit`` records are collected or the
        upstream cursor runs out, so the count of citing works may exceed
        the 10,000-entry offset window. ``filters``, ``sort``, ``select``,
        and ``page_size`` mirror :meth:`search`; a ``cites`` criterion in
        ``filters`` raises :class:`ConfigurationError`, because ``citing()``
        derives ``cites`` from ``work_id``.
        """
        merged = _dump_filters(filters)
        if "cites" in merged:
            raise ConfigurationError(
                "Pass filters['cites'] or work_id, not both; citing() derives "
                "'cites' from work_id."
            )
        merged["cites"] = self._normalize_id(work_id)
        return await self.collect(
            merged, sort=sort, select=select, limit=limit, page_size=page_size
        )

    async def referenced(self, work_id: str, *, limit: int = 100) -> list[Work]:
        """Fetch (up to ``limit`` of) the works referenced by ``work_id``."""
        if limit <= 0:
            raise ConfigurationError(f"limit must be positive, got {limit}.")
        work = await self.get(work_id)
        targets = [self._normalize_id(target) for target in work.referenced_works]
        targets = targets[:limit]
        if not targets:
            return []
        results = await self.batch_get(targets, field="id")
        return [results[target] for target in targets if target in results]

    async def reference_lines(self, work_id: str) -> list[ReferenceLine]:
        """Return the printed reference lines of a work's bibliography.

        Each line carries ``raw_reference_string`` plus ``raw_doi`` and
        ``work_id`` when the line resolved to a DOI or an OpenAlex work.
        Unlike :meth:`referenced`, unresolved lines stay in the list.
        """
        response = await self._client.request(
            "GET", f"{self._item_path(work_id)}/references"
        )
        body = self._client._parse_body(response)
        raw_lines = body.get("references") if isinstance(body, dict) else None
        req = _response_request(response)
        return [
            validate_model(ReferenceLine, line, request=req, response=response)
            for line in raw_lines or []
        ]
