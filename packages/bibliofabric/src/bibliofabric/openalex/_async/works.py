"""Client for the OpenAlex works endpoint."""

from collections.abc import Mapping, Sequence
from typing import Any, Literal, TypedDict, Unpack, override

from pydantic import BaseModel

from bibliofabric import OnError, validate_model
from bibliofabric.exceptions import ConfigurationError, ValidationError
from bibliofabric.paging import Page

from ..models import ReferenceLine, Work
from .dialect import OpenAlexResource, _dump_filters, _response_request

VALID_CORPUS_VALUES = ("core", "expansion", "all")
SEARCH_SCOPES = (
    "title",
    "title_and_abstract",
    "title_abstract_keywords",
    "exact",
    "semantic",
)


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
    parameters, and DOI-based batch retrieval.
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
        """Return downloadable PDF URLs for a work, best OA copy first.

        Reads ``pdf_url`` from ``best_oa_location``, then
        ``primary_location``, then the remaining ``locations``; duplicates
        keep their first position. Returns ``[]`` when no location carries a
        PDF. OpenAlex's own paid PDF copies (``content_urls.pdf``) are not
        included.
        """
        work = await self.get(doi_or_id)
        urls: list[str] = []
        seen: set[str] = set()
        for location in (work.best_oa_location, work.primary_location, *work.locations):
            pdf = location.pdf_url if location is not None else None
            if pdf is None or pdf in seen:
                continue
            seen.add(pdf)
            urls.append(str(pdf))
        return urls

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
