"""Client for the Semantic Scholar paper endpoints."""

from collections.abc import AsyncIterator, Mapping, Sequence
from typing import Any, override

import httpx
from pydantic import BaseModel

from bibliofabric import OnError, attached_request, validate_model
from bibliofabric.exceptions import (
    APIError,
    ConfigurationError,
    NotFoundError,
    ValidationError,
)
from bibliofabric.paging import Page

from ..dialect import PAPER_BATCH_MAX_IDS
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
    batch_records,
    fetch_list_page,
    id_path,
    strip_site_url,
)


def _filter_params(filters: BaseModel | Mapping[str, Any] | None) -> dict[str, Any]:
    """Dump filter criteria into plain query parameters."""
    if filters is None:
        return {}
    if isinstance(filters, BaseModel):
        return filters.model_dump(exclude_none=True)
    return {key: value for key, value in filters.items() if value is not None}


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
    and ``exists`` come from the resource base; ``fields`` is the
    ``select`` argument everywhere. ``get`` accepts every id form the API
    documents (``S2 id``, ``DOI:``, ``ARXIV:``, ``PMID:``, ``PMCID:``,
    ``MAG:``, ``ACL:``, ``PubMedCentral:``, ``CorpusId:``, ``URL:``) and
    also DOI resolver URLs, which normalize to the ``DOI:`` form, and
    semanticscholar.org paper URLs, which reduce to their trailing id.
    """

    path = "paper"
    model = Paper
    batch_size = PAPER_BATCH_MAX_IDS

    @override
    def _normalize_id(self, value: str) -> str:
        """Normalize DOI resolver and site URLs; other ids stay verbatim."""
        return normalize_paper_id(strip_site_url(value))

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
        fields: Sequence[str] | None = None,
    ) -> Paper:
        """Fetch one paper; 404 raises :class:`NotFoundError`.

        ``fields`` selects the returned fields (the API's ``fields``
        parameter; the same list ``select`` accepts).
        """
        return await super().get(
            id,
            select=fields if fields is not None else select,
            params=params,
        )

    @override
    def _search_path(self, query: str | None) -> str:
        """Return ``paper/search``; the query always travels on the search route."""
        return "paper/search"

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
        fields: Sequence[str] | None = None,
    ) -> Page[Paper]:
        """Fetch one page of relevance-ranked papers.

        ``fields`` selects the returned fields (the API's ``fields``
        parameter; the same list ``select`` accepts).
        """
        return await super().search(
            filters,
            query=query,
            sort=sort,
            select=fields if fields is not None else select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=params,
        )

    async def batch(
        self,
        ids: Sequence[str],
        *,
        fields: Sequence[str] | None = None,
    ) -> list[Paper]:
        """Fetch many papers in one or more ``POST /paper/batch`` calls.

        Ids use the same forms as :meth:`get`. Blank ids raise
        :class:`ConfigurationError`. The API answers ``null`` for unknown
        ids; those entries are dropped. Requests chunk at 500 ids (the
        API maximum) and are sent with retries.
        """
        cleaned = [self._normalize_id(raw_id) for raw_id in ids]
        if not all(cleaned):
            raise ConfigurationError("Each id must be a non-empty string.")
        results: list[Paper] = []
        keys = list(dict.fromkeys(cleaned))
        if not keys:
            return results
        for start in range(0, len(keys), PAPER_BATCH_MAX_IDS):
            chunk = keys[start : start + PAPER_BATCH_MAX_IDS]
            params = {"fields": ",".join(fields)} if fields else None
            response = await self._client.request(
                "POST",
                "paper/batch",
                params=params,
                json={"ids": chunk},
                retry=True,
            )
            body = self._client._parse_body(response)
            results.extend(
                validate_model(
                    Paper,
                    record,
                    request=attached_request(response),
                    response=response,
                )
                for record in batch_records(response, body, "paper/batch")
            )
        return results

    async def bulk_search(
        self,
        query: str | None = None,
        filters: PaperSearchFilters | Mapping[str, Any] | None = None,
        *,
        fields: Sequence[str] | None = None,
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
        page, _ = await self._bulk_page(
            query, filters, fields=fields, token=token, params=params
        )
        return page

    async def _bulk_page(
        self,
        query: str | None,
        filters: PaperSearchFilters | Mapping[str, Any] | None,
        *,
        fields: Sequence[str] | None,
        token: str | None,
        params: Mapping[str, Any] | None,
    ) -> tuple[Page[Paper], httpx.Response]:
        """Fetch one bulk page and keep the response for error context."""
        query_params = _filter_params(filters)
        if query:
            query_params["query"] = query
        if fields:
            query_params["fields"] = ",".join(fields)
        if token is not None:
            query_params["token"] = token
        query_params.update(params or {})
        response = await self._client.request(
            "GET", "paper/search/bulk", params=query_params
        )
        body = self._client._parse_body(response)
        unwrapper = self._client._unwrapper
        results = self._validate_records(
            unwrapper.results(body),
            on_error="raise",
            failures=None,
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
        query: str | None = None,
        filters: PaperSearchFilters | Mapping[str, Any] | None = None,
        *,
        fields: Sequence[str] | None = None,
        limit: int | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> AsyncIterator[Paper]:
        """Iterate over every matching paper by following the bulk token.

        ``limit`` bounds the number of papers yielded; ``0`` yields
        nothing and sends no request, a negative value raises
        :class:`ConfigurationError`.
        """
        if limit is not None and limit < 0:
            raise ConfigurationError(f"limit must be non-negative, got {limit}.")
        return self._bulk_iterate(
            query, filters, fields=fields, limit=limit, params=params
        )

    async def _bulk_iterate(
        self,
        query: str | None,
        filters: PaperSearchFilters | Mapping[str, Any] | None,
        *,
        fields: Sequence[str] | None,
        limit: int | None,
        params: Mapping[str, Any] | None,
    ) -> AsyncIterator[Paper]:
        if limit == 0:
            return
        token: str | None = None
        seen = 0
        while True:
            page, response = await self._bulk_page(
                query, filters, fields=fields, token=token, params=params
            )
            for paper in page.results:
                yield paper
                seen += 1
                if limit is not None and seen >= limit:
                    return
            next_token = page.next_cursor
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
        fields: Sequence[str] | None = None,
        limit: int | None = None,
        offset: int | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[Citation]:
        """Fetch one page of the papers citing ``id``.

        Each record carries the citing paper plus ``contexts``,
        ``intents``, ``contextsWithIntent``, and ``isInfluential``.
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
            fields=fields,
            limit=limit,
            offset=offset,
            extra_params=params,
        )

    async def references(
        self,
        id: str,
        *,
        fields: Sequence[str] | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> Page[Reference]:
        """Fetch one page of the papers ``id`` cites.

        Each record carries the cited paper plus the citation contexts of
        the source paper, which ``page.meta["citingPaperInfo"]`` describes.
        """
        return await fetch_list_page(
            self._client,
            f"paper/{id_path(self._normalize_id(id))}/references",
            Reference,
            fields=fields,
            limit=limit,
            offset=offset,
        )

    async def authors(
        self,
        id: str,
        *,
        fields: Sequence[str] | None = None,
        limit: int | None = None,
        offset: int | None = None,
    ) -> Page[Author]:
        """Fetch one page of the authors of ``id``."""
        return await fetch_list_page(
            self._client,
            f"paper/{id_path(self._normalize_id(id))}/authors",
            Author,
            fields=fields,
            limit=limit,
            offset=offset,
        )

    async def autocomplete(self, query: str) -> list[AutocompletePaper]:
        """Return completion candidates for a partial query.

        Candidates carry a minimal record (``id``, ``title``,
        ``authorsYear``). The API returns an empty list for no matches.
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
        fields: Sequence[str] | None = None,
        filters: PaperSearchFilters | Mapping[str, Any] | None = None,
    ) -> PaperMatch:
        """Return the paper whose title matches ``query`` best.

        ``filters`` narrows the candidates with the same criteria
        :meth:`search` accepts. Raises :class:`NotFoundError` when no
        candidate passes the relevance threshold. ``matchScore`` sits on
        the returned match.
        """
        text = query.strip()
        if not text:
            raise ConfigurationError("query must be a non-empty string.")
        params: dict[str, Any] = {"query": text, **_filter_params(filters)}
        if fields:
            params["fields"] = ",".join(fields)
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
