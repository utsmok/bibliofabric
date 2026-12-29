"""Client for the Semantic Scholar paper endpoints."""

from collections.abc import AsyncIterator, Callable, Mapping, Sequence
from typing import Any, Literal, override

import httpx
from pydantic import BaseModel

from bibliofabric import OnError, attached_request, validate_model
from bibliofabric._async.concurrency import maybe_await
from bibliofabric.exceptions import (
    APIError,
    ConfigurationError,
    NotFoundError,
    ValidationError,
)
from bibliofabric.paging import Page

from ..dialect import (
    PAPER_BATCH_EMBEDDING_FIELD,
    PAPER_BATCH_EMBEDDING_MAX_IDS,
    PAPER_BATCH_MAX_IDS,
)
from ..filters import PaperSearchFilters
from ..models import (
    Author,
    AutocompletePaper,
    Citation,
    Paper,
    PaperMatch,
    Reference,
)
from .resources import (
    SemanticScholarResource,
    fetch_list_page,
    id_path,
    request_fields,
    strip_site_url,
)

_DOI_URL_PREFIXES = (
    "https://doi.org/",
    "http://doi.org/",
    "https://dx.doi.org/",
    "http://dx.doi.org/",
)


def normalize_paper_id(value: str) -> str:
    """Return the paper id in a form the API documents.

    A DOI resolver URL such as ``https://doi.org/10.1038/nature12373``
    becomes ``DOI:10.1038/nature12373``. Every other id stays verbatim:
    prefixes keep their case (``DOI:``, ``ARXIV:``), and a bare DOI stays
    bare, which the API also accepts.
    """
    text = value.strip()
    for prefix in _DOI_URL_PREFIXES:
        if text.lower().startswith(prefix):
            return f"DOI:{text[len(prefix) :].strip()}"
    return text


class PapersResource(SemanticScholarResource[Paper]):
    """Client for the ``/paper`` routes.

    ``get``, ``search``, ``iterate``, ``collect``, ``first``, ``count``,
    and ``exists`` come from the resource base; ``select`` names the
    returned fields everywhere and travels as the API's ``fields``
    parameter. ``get`` accepts every id form the API documents (``S2 id``,
    ``DOI:``, ``ARXIV:``, ``PMID:``, ``PMCID:``, ``MAG:``, ``ACL:``,
    ``PubMedCentral:``, ``CorpusId:``, ``URL:``) and also DOI resolver
    URLs, which normalize to the ``DOI:`` form, and semanticscholar.org
    paper URLs, which reduce to their trailing id.

    ``iterate`` and ``collect`` follow the bulk continuation token by
    default, so a harvest is not capped at the 10,000-record window of
    ``/paper/search``; pass ``via="search"`` for the relevance-ranked
    offset route. ``first()`` stays relevance-ordered and uses
    ``search()``.
    """

    path = "paper"
    model = Paper
    batch_size = PAPER_BATCH_MAX_IDS
    id_field = "paper_id"

    @override
    def _normalize_id(self, value: str) -> str:
        """Normalize DOI resolver and site URLs; other ids stay verbatim."""
        return normalize_paper_id(strip_site_url(value))

    @override
    def _batch_chunk_size(
        self,
        size: int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> int:
        """Cap a chunk at 400 ids when the call asks for ``embedding.specter_v2``.

        Such a row is about 18,899 bytes, and 500 of them come close to
        the 10 MB cap on the answer of ``/paper/batch``.
        """
        size = super()._batch_chunk_size(size, select=select, params=params)
        if PAPER_BATCH_EMBEDDING_FIELD in request_fields(select, params):
            size = min(size, PAPER_BATCH_EMBEDDING_MAX_IDS)
        return size

    @override
    def _record_keys(self, entity: Paper, field: str) -> list[str]:
        """Key a paper by every requestable id its ``externalIds`` carry.

        ``/paper/batch`` accepts ``DOI:``, ``PMID:``, ``PMCID:``, ``ARXIV:``,
        ``CorpusId:``, and ``MAG:`` ids, but answers records whose only
        always-present key is ``paperId``, so keying by ``paper_id`` alone
        dropped every record the caller addressed by another id form (issue
        #28). DOIs match case-insensitively, so both spellings are yielded.
        """
        if field not in ("id", self.id_field):
            return super()._record_keys(entity, field)
        keys: list[str] = []
        if entity.paper_id is not None:
            keys.append(self._normalize_id(str(entity.paper_id)))
        external = entity.external_ids
        if external is not None:
            if external.doi:
                keys.append(f"DOI:{external.doi}")
                keys.append(f"DOI:{external.doi.lower()}")
            if external.pubmed:
                keys.append(f"PMID:{external.pubmed}")
            if external.pubmed_central:
                keys.append(f"PMCID:{external.pubmed_central}")
            if external.arxiv:
                keys.append(f"ARXIV:{external.arxiv}")
            if external.corpus_id is not None:
                keys.append(f"CorpusId:{external.corpus_id}")
            if external.mag:
                keys.append(f"MAG:{external.mag}")
        if not keys:
            # Keep the base's contract: a record that carries no value for
            # the batch field is a subclass bug, not a data condition.
            super()._record_keys(entity, self.id_field)
        return keys

    @override
    def _search_path(self, query: str | None) -> str:
        """Return ``paper/search``; the query always travels on the search route."""
        return "paper/search"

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
        via: Literal["bulk", "search"] = "bulk",
    ) -> AsyncIterator[Paper]:
        """Iterate over every matching paper.

        With ``via="bulk"`` (the default) the walk follows the
        continuation token of ``/paper/search/bulk``, whose results are
        ordered by corpus id rather than relevance and which has no
        10,000-record window; ``cursor`` resumes a saved harvest from its
        ``on_page`` checkpoint. With ``via="search"`` the walk pages the
        relevance-ranked ``/paper/search`` route by offset, which the API
        caps at ``offset + page size < 10,000``. ``limit`` bounds the
        number of papers yielded in both modes; ``0`` yields nothing and
        sends no request, a negative value raises
        :class:`ConfigurationError`. ``page_size`` is a search-mode
        option: the bulk route takes no page size.
        """
        _check_via(via)
        _check_limit(limit)
        _check_on_error(on_error)
        if via == "bulk":
            if page_size is not None:
                raise ConfigurationError(
                    "The bulk token route takes no page_size; pass "
                    'via="search" to page /paper/search.'
                )
            if isinstance(query, BaseModel):
                raise ConfigurationError(_QUERY_AS_FILTERS_MESSAGE)
            return self._bulk_walk(
                filters,
                query=query,
                sort=sort,
                select=select,
                limit=limit,
                cursor=cursor,
                on_error=on_error,
                failures=failures,
                on_page=on_page,
                params=params,
            )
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
            params=params,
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
        via: Literal["bulk", "search"] = "bulk",
    ) -> list[Paper]:
        """Collect ``iterate()`` output into a list, optionally bounded."""
        collected: list[Paper] = [
            entity
            async for entity in self.iterate(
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
                params=params,
                via=via,
            )
        ]
        return collected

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
    ) -> Paper | None:
        """Return the top relevance hit, or ``None`` when there is none.

        Unlike ``iterate()``/``collect()``, which default to the corpus-id
        order of the bulk route, ``first()`` reads the first row of the
        relevance-ranked ``/paper/search`` route. ``cursor`` belongs to
        the bulk walk and is rejected here.
        """
        if cursor is not None:
            raise ConfigurationError(
                "first() reads the relevance-ranked /paper/search route, "
                "which takes no cursor; resume a bulk harvest with "
                "iterate(cursor=...) or collect(cursor=...)."
            )
        page = await self.search(
            filters,
            query=query,
            sort=sort,
            select=select,
            page_size=page_size,
            on_error=on_error,
            failures=failures,
            params=params,
        )
        return page.results[0] if page.results else None

    async def bulk_search(
        self,
        filters: PaperSearchFilters | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        select: Sequence[str] | None = None,
        token: str | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[Paper]:
        """Fetch one page of up to 1000 papers from ``/paper/search/bulk``.

        Bulk search returns basic paper data ordered by corpus id, not by
        relevance, and has no ``limit`` parameter: a page holds up to
        1000 records whatever the caller asks for. When more papers match,
        ``page.next_cursor`` carries the continuation token; pass it back
        as ``token``. ``params`` adds query parameters the method does not
        name, such as ``sort`` (``citationCount:desc`` or
        ``publicationDate:asc``).
        """
        if isinstance(query, BaseModel):
            raise ConfigurationError(_QUERY_AS_FILTERS_MESSAGE)
        page, _ = await self._bulk_page(
            filters,
            query=query,
            select=select,
            token=token,
            params=params,
        )
        return page

    async def _bulk_page(
        self,
        filters: BaseModel | Mapping[str, Any] | None,
        *,
        query: str | None,
        select: Sequence[str] | None,
        token: str | None,
        params: Mapping[str, Any] | None,
        sort: str | Sequence[str] | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
    ) -> tuple[Page[Paper], httpx.Response]:
        """Fetch one bulk page and keep the response for error context."""
        query_params = self._build_filter_params(filters)
        if isinstance(query, BaseModel):
            raise ConfigurationError(_QUERY_AS_FILTERS_MESSAGE)
        if query:
            query_params["query"] = query
        if select:
            query_params["fields"] = ",".join(select)
        if token is not None:
            query_params["token"] = token
        if sort is not None:
            query_params["sort"] = sort if isinstance(sort, str) else ",".join(sort)
        query_params.update(params or {})
        response = await self._client.request(
            "GET", "paper/search/bulk", params=query_params
        )
        body = self._client._parse_body(response)
        unwrapper = self._client._unwrapper
        results = self._validate_records(
            unwrapper.results(body),
            on_error=on_error,
            failures=failures,
            request=attached_request(response),
            response=response,
        )
        page = Page(
            results=results,
            total=unwrapper.total(body),
            next_cursor=unwrapper.next_cursor(body),
            page=None,
            meta=unwrapper.meta(body),
        )
        return page, response

    def bulk_iterate(
        self,
        filters: PaperSearchFilters | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        select: Sequence[str] | None = None,
        limit: int | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> AsyncIterator[Paper]:
        """Iterate over every matching paper by following the bulk token.

        ``limit`` bounds the number of papers yielded; ``0`` yields
        nothing and sends no request, a negative value raises
        :class:`ConfigurationError`. ``iterate()`` covers the same walk
        and additionally supports ``cursor``, ``on_page``, ``sort``, and
        ``on_error``.
        """
        _check_limit(limit)
        _check_on_error("raise")
        if isinstance(query, BaseModel):
            raise ConfigurationError(_QUERY_AS_FILTERS_MESSAGE)
        return self._bulk_walk(
            filters,
            query=query,
            sort=None,
            select=select,
            limit=limit,
            cursor=None,
            on_error="raise",
            failures=None,
            on_page=None,
            params=params,
        )

    async def _bulk_walk(
        self,
        filters: BaseModel | Mapping[str, Any] | None,
        *,
        query: str | None,
        sort: str | Sequence[str] | None,
        select: Sequence[str] | None,
        limit: int | None,
        cursor: str | None,
        on_error: OnError,
        failures: list[ValidationError] | None,
        on_page: Callable[[int, str | None], Any] | None,
        params: Mapping[str, Any] | None,
    ) -> AsyncIterator[Paper]:
        if limit == 0:
            return
        token: str | None = cursor
        seen = 0
        page_number = 0
        while True:
            page, response = await self._bulk_page(
                filters,
                query=query,
                select=select,
                token=token,
                params=params,
                sort=sort,
                on_error=on_error,
                failures=failures,
            )
            page_number += 1
            for record in page.results:
                yield record
                seen += 1
                if limit is not None and seen >= limit:
                    return
            next_token = page.next_cursor
            if on_page is not None:
                await maybe_await(on_page(page_number, next_token))
            if next_token is None:
                return
            if next_token == token:
                raise APIError(
                    f"Bulk search answered the same continuation token "
                    f"{next_token!r} twice; stopping to avoid an endless loop.",
                    request=attached_request(response),
                    response=response,
                )
            token = next_token

    async def citations(
        self,
        id: str,
        *,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        offset: int | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[Citation]:
        """Fetch one page of the papers citing ``id``.

        Each record carries the citing paper plus ``contexts``,
        ``intents``, ``contexts_with_intent``, and ``is_influential``.
        ``page.next_cursor`` is the next offset, or ``None`` on the last
        page. ``params`` adds query parameters the method does not name,
        such as ``publicationDateOrYear`` (``2020:2021``). The papers of
        an author see only their most recent 10,000 citation and
        reference edges.
        """
        return await fetch_list_page(
            self._client,
            f"paper/{id_path(self._normalize_id(id))}/citations",
            Citation,
            select=select,
            page_size=page_size,
            offset=offset,
            extra_params=params,
        )

    async def references(
        self,
        id: str,
        *,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        offset: int | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[Reference]:
        """Fetch one page of the papers ``id`` cites.

        Each record carries the cited paper plus the citation contexts of
        the source paper, which ``page.meta["citingPaperInfo"]`` describes.
        ``params`` adds query parameters the method does not name.
        """
        return await fetch_list_page(
            self._client,
            f"paper/{id_path(self._normalize_id(id))}/references",
            Reference,
            select=select,
            page_size=page_size,
            offset=offset,
            extra_params=params,
        )

    async def authors(
        self,
        id: str,
        *,
        select: Sequence[str] | None = None,
        page_size: int | None = None,
        offset: int | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[Author]:
        """Fetch one page of the authors of ``id``.

        ``params`` adds query parameters the method does not name.
        """
        return await fetch_list_page(
            self._client,
            f"paper/{id_path(self._normalize_id(id))}/authors",
            Author,
            select=select,
            page_size=page_size,
            offset=offset,
            extra_params=params,
        )

    async def autocomplete(self, query: str) -> list[AutocompletePaper]:
        """Return completion candidates for a partial query.

        Candidates carry a minimal record (``id``, ``title``,
        ``authors_year``). The API returns an empty list for no matches.
        """
        text = query.strip()
        if not text:
            raise ConfigurationError("query must be a non-empty string.")
        response = await self._client.request(
            "GET", "paper/autocomplete", params={"query": text}
        )
        body = self._client._parse_body(response)
        return [
            validate_model(
                AutocompletePaper,
                record,
                request=attached_request(response),
                response=response,
            )
            for record in self._client._unwrapper.results(body)
        ]

    async def search_match(
        self,
        query: str,
        *,
        select: Sequence[str] | None = None,
        filters: PaperSearchFilters | Mapping[str, Any] | None = None,
    ) -> PaperMatch:
        """Return the paper whose title matches ``query`` best.

        ``filters`` narrows the candidates with the same criteria
        :meth:`search` accepts. Raises :class:`NotFoundError` when no
        candidate passes the relevance threshold. ``match_score`` sits on
        the returned match.
        """
        text = query.strip()
        if not text:
            raise ConfigurationError("query must be a non-empty string.")
        params: dict[str, Any] = {
            "query": text,
            **self._build_filter_params(filters),
        }
        if select:
            params["fields"] = ",".join(select)
        response = await self._client.request(
            "GET", "paper/search/match", params=params
        )
        body = self._client._parse_body(response)
        records = [
            record
            for record in self._client._unwrapper.results(body)
            if isinstance(record, dict)
        ]
        if not records:
            raise NotFoundError(
                f"No paper matches the title {text!r}.",
                request=attached_request(response),
                response=response,
            )
        return PaperMatch.from_record(
            records[0],
            request=attached_request(response),
            response=response,
        )


_QUERY_AS_FILTERS_MESSAGE = (
    "Got a filter model as query. Pass search text as query=... and "
    "filters as the first positional argument."
)


def _check_via(via: str) -> None:
    if via not in ("bulk", "search"):
        raise ConfigurationError(f'via must be "bulk" or "search", got {via!r}.')


def _check_limit(limit: int | None) -> None:
    if limit is not None and limit < 0:
        raise ConfigurationError(f"limit must be non-negative, got {limit}.")


def _check_on_error(on_error: OnError) -> None:
    if on_error not in ("raise", "skip"):
        raise ConfigurationError(
            f"on_error must be 'raise' or 'skip', got {on_error!r}."
        )
