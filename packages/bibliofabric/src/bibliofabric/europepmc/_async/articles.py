"""Clients for article search and the per-article Europe PMC routes."""

import re
from collections.abc import AsyncIterator, Callable, Mapping, Sequence
from typing import Any, override
from urllib.parse import quote

import httpx
from pydantic import BaseModel

from bibliofabric import OnError, attached_request, validate_model
from bibliofabric.exceptions import (
    ConfigurationError,
    NotFoundError,
    ValidationError,
    WithheldError,
)
from bibliofabric.ids import normalize_pmcid, normalize_pmid
from bibliofabric.jats import JatsArticle, parse_jats
from bibliofabric.paging import Page

from ..models import (
    Article,
    ArticleStatusInput,
    Citation,
    DatabaseLink,
    DataLinksResponse,
    EvaluationsResponse,
    FieldsResponse,
    LabsLinksResponse,
    StatusUpdateRequest,
    StatusUpdateResponse,
    XmlDocument,
)
from ..models.search import ResultType
from ._concurrency import maybe_await
from .resources import EUROPEPMC_DIALECT, EUROPEPMC_LIST_DIALECT, EuropePmcResource

#: Seconds the ``supplementaryFiles`` route waits for its answer. The route
#: builds the ZIP on request: three answers on 2026-12-28 and 2026-12-29 took
#: 16, 34 and 58 seconds to the first byte, past the 30 second default.
_SUPPLEMENT_TIMEOUT = 180.0

_SORT_FIELDS = (
    "CITED",
    "P_PDATE_D",
    "PDATE",
    "AUTHOR_ID",
    "RELEVANCE",
)

_PMID_URL_HOSTS = (
    "pubmed.ncbi.nlm.nih.gov/",
    "www.ncbi.nlm.nih.gov/pubmed/",
)
_PMC_URL_HOSTS = (
    "pmc.ncbi.nlm.nih.gov/articles/",
    "www.ncbi.nlm.nih.gov/pmc/articles/",
)


def _check_on_error(on_error: OnError) -> None:
    if on_error not in ("raise", "skip"):
        raise ConfigurationError(
            f"on_error must be 'raise' or 'skip', got {on_error!r}."
        )


def _article_id_from_url(text: str) -> tuple[str, str]:
    """Return the ``(source, id)`` pair a copied article URL points at.

    Accepts Europe PMC article and abstract links
    (``https://europepmc.org/article/MED/23903748``), PubMed article links
    such as ``https://pubmed.ncbi.nlm.nih.gov/23903748/`` (source ``MED``),
    and PubMed Central links such as
    ``https://pmc.ncbi.nlm.nih.gov/articles/PMC4221854/`` (source ``PMC``).
    """
    lowered = text.lower()
    if "europepmc.org/" in lowered:
        tail = text[lowered.index("europepmc.org/") + len("europepmc.org/") :]
        parts = [part for part in tail.split("/") if part]
        if parts and parts[0].lower() in ("article", "abstract"):
            parts = parts[1:]
        match parts:
            case [source, bare]:
                return source.upper(), bare
        raise ConfigurationError(
            f"Cannot read a source and id from the Europe PMC URL {text!r}; "
            "expected the /article/{source}/{id} path form."
        )
    if any(host in lowered for host in _PMID_URL_HOSTS):
        bare = normalize_pmid(text)
        if bare.isdigit():
            return "MED", bare
    elif any(host in lowered for host in _PMC_URL_HOSTS):
        bare = normalize_pmcid(text)
        if bare.upper().startswith("PMC"):
            return "PMC", bare
    raise ConfigurationError(
        f"{text!r} is not a Europe PMC, PubMed, or PubMed Central article "
        "URL this client can read."
    )


def split_article_id(id: str) -> tuple[str, str]:
    """Split an article id into its source code and bare id.

    Accepts the combined forms ``MED:23903748`` and ``MED/23903748``, a bare
    accession whose source code the value itself carries
    (``PMC13810549``), and copied article URLs (see
    :func:`_article_id_from_url`).

    Raises:
        ConfigurationError: when the id carries no source. Europe PMC
            answers a source-less id (a bare PMID such as ``23903748``)
            only through the search route; search it with
            ``client.articles.search(query="EXT_ID:23903748")``.
    """
    text = str(id).strip()
    if "://" in text:
        return _article_id_from_url(text)
    if ":" in text:
        source, _, bare = text.partition(":")
    elif "/" in text:
        source, _, bare = text.partition("/")
    elif text.startswith(("PMC", "pmc")) and text[3:].isdigit():
        return "PMC", text
    else:
        raise ConfigurationError(
            f"Europe PMC article ids must name their source, as in "
            f"'MED:23903748' or 'PMC13810549', got {text!r}. Search a "
            f"source-less id with client.articles.search(query='EXT_ID:{text}')."
        )
    source = source.strip().upper()
    if not source or not bare.strip():
        raise ConfigurationError(
            f"Europe PMC article ids must name their source, as in "
            f"'MED:23903748' or 'PMC13810549', got {text!r}. Search a "
            f"source-less id with client.articles.search(query='EXT_ID:{text}')."
        )
    return source, bare.strip()


def _id_path(id: str) -> str:
    """Return the quoted path prefix for a bare or combined article id.

    A combined id (``MED:23903748`` or ``MED/23903748``) becomes two path
    segments; the API rejects a percent-encoded slash inside one segment
    with an HTML 400 page. A bare accession (``PMC13810549``, ``NBK32884``)
    stays one segment, the form the XML and file routes serve.
    """
    text = str(id).strip()
    if not text:
        raise ConfigurationError(
            "Europe PMC article ids must be non-empty, got an empty id."
        )
    if ":" in text or "/" in text:
        source, bare = split_article_id(text)
        return f"{quote(source, safe='')}/{quote(bare, safe='')}"
    return quote(text, safe="")


class ArticlesResource(EuropePmcResource[Article]):
    """Client for article records: ``/search`` queries and the article routes.

    Search pages with ``cursorMark`` tokens (the framework walks them);
    ``nextCursorMark`` repeats unchanged once the result list is exhausted.
    Records come back in ``resultType=lite`` shape unless the caller asks
    for ``result_type="core"``; the model accepts both. ``get()`` serves the
    ``/article/{source}/{id}`` route, and the sibling routes (references,
    citations, database links, XML full text, and more) hang off the same
    resource as named methods; the list routes reuse the framework paging
    support.
    """

    path = "search"
    model = Article
    dialect = EUROPEPMC_DIALECT
    # A batch route does not exist for articles; a search query can match ids.
    batch_size = 0

    # Keys the routes answer around the record (the 200 miss payload for an
    # unknown id carries ``hitCount`` and ``errorList`` without any record
    # key), so the miss guard ignores them when it looks for record keys.
    _ENVELOPE_KEYS = frozenset(
        {
            "version",
            "hitCount",
            "errorList",
            "request",
            "cursorMark",
            "nextCursorMark",
            "page",
            "pageSize",
        }
    )

    @override
    def _item_path(self, id: str | int) -> str:
        """Return ``article/{source}/{id}`` for a combined article id."""
        source, bare = split_article_id(str(id))
        return f"article/{quote(source, safe='')}/{quote(bare, safe='')}"

    @override
    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
        result_type: ResultType = "core",
    ) -> Article:
        """Fetch one article record from ``/article/{source}/{id}``.

        Ids accept the combined forms (``MED:23903748``, ``MED/23903748``),
        bare accessions such as ``PMC13810549``, and copied article URLs
        (Europe PMC, PubMed, and PubMed Central links).

        Args:
            id: The article id in any accepted form.
            select: Field selection; Europe PMC supports none, so a value
                raises :class:`ConfigurationError`.
            params: Extra query parameters for the article route.
            result_type: ``"idlist"``, ``"lite"``, or ``"core"`` (the
                default; adds abstracts, MeSH headings, grants, and full
                text URLs).

        Raises:
            ConfigurationError: when the id carries no source. Search a
                source-less id with
                ``client.articles.search(query="EXT_ID:...")``.
        """
        merged: dict[str, Any] = {"format": "json", "resultType": result_type}
        if params:
            merged.update(params)
        return await super().get(id, select=select, params=merged)

    @override
    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when the article exists; 404 returns ``False``.

        Sends ``GET`` with ``resultType=lite``, the cheapest record shape.
        ``HEAD`` is not usable because the gateway answers it with 200
        whether the article exists.
        """
        try:
            await self.get(id, result_type="lite")
        except NotFoundError:
            return False
        return True

    @override
    def _validate(
        self,
        data: Any,
        *,
        request: httpx.Request | None = None,
        response: httpx.Response | None = None,
    ) -> Article:
        """Validate one record; a miss payload raises ``NotFoundError``.

        Europe PMC answers 200 with an ``errorList`` envelope for an
        unknown id instead of 404. Such a payload carries none of the keys
        ``Article`` declares, so it would otherwise surface as a
        ``ValidationError``.
        """
        declared = self._model_keys() - self._ENVELOPE_KEYS
        if isinstance(data, dict) and declared and not data.keys() & declared:
            present = ", ".join(sorted(str(key) for key in data)) or "none"
            raise NotFoundError(
                "Europe PMC answered no article for this id "
                f"(payload keys: {present}).",
                request=request,
                response=response,
            )
        return super()._validate(data, request=request, response=response)

    @override
    async def search(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        result_type: ResultType = "core",
        synonym: bool = False,
        page_size: int | None = None,
        page: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[Article]:
        """Fetch one page of search results as a typed :class:`Page`.

        Args:
            query: Europe PMC query string (for example
                ``"DOI:10.1038/nature12373"`` or ``"cancer AND OPEN_ACCESS:Y"``).
            result_type: ``"idlist"``, ``"lite"`` (metadata scalars), or
                ``"core"`` (adds abstracts, MeSH headings, grants, full text
                URLs, and more).
            synonym: Expand query terms with MeSH synonyms.
            sort: Sort expression such as ``"CITED desc"``,
                ``["CITED", "desc"]``, or ``"P_PDATE_D asc"``.

        Returns:
            One page with ``total`` set to ``hitCount`` and ``next_cursor``
            set to ``nextCursorMark``.
        """
        sort = self._normalize_sort(sort)
        return await super().search(
            filters,
            query=query,
            sort=sort,
            select=select,
            page_size=page_size,
            page=page,
            cursor=cursor,
            on_error=on_error,
            failures=failures,
            params=self._extra_params(result_type, synonym=synonym, params=params),
        )

    @override
    def iterate(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        result_type: ResultType = "core",
        synonym: bool = False,
        page_size: int | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> AsyncIterator[Article]:
        """Iterate over all matching records, cursor page by cursor page.

        The framework stops when ``nextCursorMark`` repeats, which the API
        does once the result list is exhausted.
        """
        sort = self._normalize_sort(sort)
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
            params=self._extra_params(result_type, synonym=synonym, params=params),
        )

    async def search_post(
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        result_type: ResultType = "core",
        synonym: bool = False,
        page_size: int | None = None,
        page: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Page[Article]:
        """Fetch one page of search results over ``POST /searchPOST``.

        The route is the same search as :meth:`search` with the parameters
        sent as an ``application/x-www-form-urlencoded`` body; the envelope
        and the ``cursorMark`` paging are identical. It is a read-only POST,
        so the request is retried.
        """
        _check_on_error(on_error)
        sort = self._normalize_sort(sort)
        query_params = self._search_params(
            filters=filters,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            params=self._extra_params(result_type, synonym=synonym, params=params),
        )
        response = await self._client.request(
            "POST",
            "searchPOST",
            data=query_params,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            retry=True,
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
        return Page(
            results=results,
            total=unwrapper.total(body),
            next_cursor=unwrapper.next_cursor(body),
            page=page,
            meta=unwrapper.meta(body),
        )

    def iterate_post(  # noqa: PLR0913 (mirrors search_post plus iterate() paging)
        self,
        filters: BaseModel | Mapping[str, Any] | None = None,
        *,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        result_type: ResultType = "core",
        synonym: bool = False,
        page_size: int | None = None,
        limit: int | None = None,
        cursor: str | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> AsyncIterator[Article]:
        """Iterate over all matching records over ``POST /searchPOST``.

        The route pages with ``cursorMark`` tokens exactly like the GET
        search; iteration stops when ``nextCursorMark`` repeats. ``limit``
        bounds the number of records; ``on_page(page_number, next_cursor)``
        checkpoints progress after every fetched page. ``limit=0`` sends no
        request.
        """
        _check_on_error(on_error)
        sort = self._normalize_sort(sort)
        if limit is not None and limit < 0:
            raise ConfigurationError(f"limit must be non-negative, got {limit}.")

        async def _generator() -> AsyncIterator[Article]:
            current = cursor if cursor is not None else "*"
            page_number = 0
            fetched = 0
            while True:
                if limit is not None and fetched >= limit:
                    return
                page = await self.search_post(
                    filters,
                    query=query,
                    sort=sort,
                    select=select,
                    result_type=result_type,
                    synonym=synonym,
                    page_size=page_size,
                    cursor=current,
                    on_error=on_error,
                    failures=failures,
                    params=params,
                )
                page_number += 1
                next_cursor = page.next_cursor
                for record in page.results:
                    yield record
                    fetched += 1
                    if limit is not None and fetched >= limit:
                        break
                if on_page is not None:
                    await maybe_await(on_page(page_number, next_cursor))
                if limit is not None and fetched >= limit:
                    return
                if not page.results or next_cursor is None or next_cursor == current:
                    return
                current = next_cursor

        return _generator()

    async def index_terms(self) -> list[str]:
        """Return the searchable index terms of the ``/fields`` endpoint."""
        response = await self._client.request(
            "GET", "fields", params={"format": "json"}
        )
        body = self._client._parse_body(response)
        document = validate_model(
            FieldsResponse,
            body,
            request=attached_request(response),
            response=response,
        )
        entries = (
            document.search_term_list.search_terms
            if document.search_term_list is not None
            else None
        )
        terms = entries or []
        return [term.term for term in terms if term.term]

    @staticmethod
    def _extra_params(
        result_type: ResultType, *, synonym: bool, params: Mapping[str, Any] | None
    ) -> dict[str, Any]:
        """Merge ``resultType`` and ``synonym`` into the caller parameters."""
        extra: dict[str, Any] = {
            "resultType": result_type,
            "synonym": "true" if synonym else "false",
        }
        if params:
            extra.update(params)
        return extra

    @staticmethod
    def _normalize_sort(sort: str | Sequence[str] | None) -> str | None:
        """Validate a sort expression and return it as the API's string form.

        Sequences such as ``["CITED", "desc"]`` are joined with a space, the
        separator the API expects. Rejects expressions whose field is one
        the API would answer with an error page.
        """
        if sort is None:
            return None
        expression = (
            " ".join(sort)
            if isinstance(sort, Sequence) and not isinstance(sort, str)
            else str(sort)
        )
        words = expression.split()
        head = words[0] if words else ""
        if head not in _SORT_FIELDS:
            raise ConfigurationError(
                f"Europe PMC sort must start with one of {_SORT_FIELDS}, "
                f"got {expression!r}."
            )
        return expression

    async def full_text_xml(self, id: str) -> XmlDocument:
        """Return the JATS full text of an open access article as text.

        ``id`` is a bare Europe PMC id such as ``PMC13810549`` (a PMCID),
        or a combined id such as ``MED:23903748`` / ``MED/23903748``. Only
        records in the Europe PMC open access subset have full text: the
        route answers 404 for the others, or HTTP 200 with a small wrapper
        document. A wrapper that says ``isOpenAccess="N"`` raises
        :class:`~bibliofabric.WithheldError`; any other wrapper raises
        :class:`~bibliofabric.NotFoundError`. Use :meth:`full_text` for a
        typed read of the document.
        """
        return await self._fetch_xml(f"{_id_path(id)}/fullTextXML")

    async def full_text(self, id: str) -> JatsArticle:
        """Return the typed read of the JATS full text of an open access article.

        ``id`` takes the same forms as :meth:`full_text_xml`, and a miss
        raises the same errors. The document is read by
        :func:`bibliofabric.jats.parse_jats`, which raises
        :class:`~bibliofabric.ValidationError` when the root is not an
        ``article``.
        """
        document = await self._fetch_xml(f"{_id_path(id)}/fullTextXML")
        return parse_jats(document.xml)

    async def book_xml(self, id: str) -> XmlDocument:
        """Return the book XML of an open access bookshelf entry.

        ``id`` is the Europe PMC NBK accession (for example ``NBK32884``),
        the book's metadata PMID, or a combined id such as
        ``PMC:PMC4221854``. For a valid id without open access XML the
        API answers HTTP 200 with a wrapper document; the client raises
        :class:`~bibliofabric.WithheldError`, a
        :class:`~bibliofabric.NotFoundError`, for that answer.
        """
        return await self._fetch_xml(f"{_id_path(id)}/bookXML")

    async def supplementary_files(
        self, id: str, *, include_inline_image: bool = False
    ) -> bytes:
        """Return the supplementary files of an article as a ZIP archive.

        ``id`` is a bare Europe PMC id such as ``PMC13810549`` or a combined
        id such as ``MED:23903748``.

        The bundle holds the declared supplementary files only. Without the
        ``includeInlineImage`` parameter the route adds every inline image
        of the article (PMC1817752: 4 members of about 34 KB, against 14 of
        about 132 KB), so the client sends ``includeInlineImage=no`` unless
        ``include_inline_image=True``.

        A record that is not open access answers HTTP 200 with a small
        ``errorBean`` XML document instead of a ZIP. The client raises
        :class:`~bibliofabric.WithheldError` for that body, and
        :class:`~bibliofabric.NotFoundError` for any other body that is not
        a ZIP archive.
        """
        path = f"{_id_path(id)}/supplementaryFiles"
        response = await self._client.request(
            "GET",
            path,
            params={"includeInlineImage": "true" if include_inline_image else "no"},
            # The route answers 406 to ``application/octet-stream``.
            headers={"Accept": "application/zip"},
            timeout=max(self._client.settings.timeout, _SUPPLEMENT_TIMEOUT),
        )
        return _zip_body(response, path)

    async def references(
        self, id: str, *, page: int | None = None, page_size: int | None = None
    ) -> Page[Citation]:
        """Fetch one page of the reference list of an article.

        Paging uses ``page`` and ``pageSize``; ``total`` is the reference
        count of the article.
        """
        client = _ArticleListResource(self, str(id), "references", model=Citation)
        return await client.search(page=page, page_size=page_size)

    async def citations(
        self, id: str, *, page: int | None = None, page_size: int | None = None
    ) -> Page[Citation]:
        """Fetch one page of the citation list (citing articles) of an article."""
        client = _ArticleListResource(self, str(id), "citations", model=Citation)
        return await client.search(page=page, page_size=page_size)

    async def database_links(
        self, id: str, *, page: int | None = None, page_size: int | None = None
    ) -> Page[DatabaseLink]:
        """Fetch one page of the curated database cross-references of an article."""
        client = _ArticleListResource(
            self, str(id), "databaseLinks", model=DatabaseLink
        )
        return await client.search(page=page, page_size=page_size)

    async def data_links(
        self,
        id: str,
        *,
        category: str | None = None,
        obtained_by: str | None = None,
    ) -> DataLinksResponse:
        """Return the data links of an article (not paged, one envelope).

        ``category`` selects a data link category (for example ``ALT`` for
        Altmetric); ``obtained_by`` filters on the link source.
        """
        source, bare = split_article_id(str(id))
        params: dict[str, str] = {"format": "json"}
        if category:
            params["category"] = category
        if obtained_by:
            params["obtainedBy"] = obtained_by
        response = await self._client.request(
            "GET",
            f"{quote(source, safe='')}/{quote(bare, safe='')}/datalinks",
            params=params,
        )
        body = self._client._parse_body(response)
        return validate_model(
            DataLinksResponse,
            body,
            request=attached_request(response),
            response=response,
        )

    async def labs_links(
        self, id: str, *, page: int | None = None, page_size: int | None = None
    ) -> LabsLinksResponse:
        """Return the per-provider link counts of an article.

        Paging applies to the provider list.
        """
        source, bare = split_article_id(str(id))
        params: dict[str, str] = {"format": "json"}
        if page is not None:
            params["page"] = str(page)
        if page_size is not None:
            params["pageSize"] = str(page_size)
        response = await self._client.request(
            "GET",
            f"{quote(source, safe='')}/{quote(bare, safe='')}/labsLinks",
            params=params,
        )
        body = self._client._parse_body(response)
        return validate_model(
            LabsLinksResponse,
            body,
            request=attached_request(response),
            response=response,
        )

    async def status_updates(
        self, ids: str | list[str], *, source: str | None = None
    ) -> StatusUpdateResponse:
        """Return the status updates of articles (the status monitor).

        This is the ``POST /status-update-search`` route: it reports the
        publication status changes Europe PMC recorded for the queried
        articles (for example preprints that received a published version).
        It is a read-only POST, so the request is retried.

        Args:
            ids: One article id or a list of them. Combined ids use the
                ``SOURCE:ID`` form (``"MED:23903748"``); bare ids such as
                ``"PPR324115"`` take ``source`` as their source code.
            source: Source code for bare external ids (``PPR``, ``PMC``,
                ``MED``); required when ``ids`` carries a bare id.
        """
        inputs: list[ArticleStatusInput] = []
        for entry in [ids] if isinstance(ids, str) else list(ids):
            text = str(entry)
            if not text.strip():
                raise ConfigurationError(
                    "Europe PMC article ids must be non-empty, got an empty id."
                )
            if ":" in text or "/" in text:
                source_code, bare = split_article_id(text)
                inputs.append(ArticleStatusInput(src=source_code, ext_id=bare))
            elif source:
                inputs.append(ArticleStatusInput(src=source.upper(), ext_id=text))
            else:
                raise ConfigurationError(
                    f"Bare external id {text!r} needs a source= value "
                    "(for example source='PPR')."
                )
        request_body = StatusUpdateRequest(ids=inputs)
        response = await self._client.request(
            "POST",
            "status-update-search",
            params={"format": "json"},
            json=request_body.model_dump(by_alias=True, exclude_none=True),
            headers={"Content-Type": "application/json"},
            retry=True,
        )
        body = self._client._parse_body(response)
        return validate_model(
            StatusUpdateResponse,
            body,
            request=attached_request(response),
            response=response,
        )

    async def evaluations(self, id: str) -> EvaluationsResponse:
        """Return the community evaluations (peer reviews) of an article."""
        source, bare = split_article_id(str(id))
        response = await self._client.request(
            "GET",
            f"evaluations/{quote(source, safe='')}/{quote(bare, safe='')}",
            params={"format": "json"},
        )
        body = self._client._parse_body(response)
        return validate_model(
            EvaluationsResponse,
            body,
            request=attached_request(response),
            response=response,
        )

    async def _fetch_xml(self, path: str) -> XmlDocument:
        """Fetch an XML route and wrap the document text with its extras."""
        response = await self._client.request(
            "GET", path, headers={"Accept": "application/xml"}
        )
        text = response.text
        if _WRAPPER_ROOT_RE.match(text):
            document = _parse_xml_wrapper(text)
            error_class: type[NotFoundError] = (
                WithheldError if document.is_open_access == "N" else NotFoundError
            )
            raise error_class(
                f"Europe PMC answered no document for {path}: {document.message}",
                request=attached_request(response),
                response=response,
            )
        return XmlDocument(xml=text)


def _parse_xml_wrapper(text: str) -> XmlDocument:
    """Parse the small wrapper document the XML routes answer for misses.

    The wrapper is a namespace-heavy document (for example
    ``<ns4:fullTextXMLBean ...><fullTextXML><pmId>...</pmId>
    <message>...</message><isOpenAccess>N</isOpenAccess></fullTextXML>``,
    sometimes without the namespace declarations), so the two route extras
    are extracted with plain element matches instead of an XML parser.
    """
    document = XmlDocument(xml=text)
    message = _MESSAGE_RE.search(text)
    open_access = _OPEN_ACCESS_RE.search(text)
    if message is not None:
        document.message = message.group(1).strip()
    if open_access is not None:
        document.is_open_access = open_access.group(1).strip()
    return document


def _zip_body(response: httpx.Response, path: str) -> bytes:
    """Return the ZIP archive in ``response``, or raise for a body that is not one.

    The ``supplementaryFiles`` route answers HTTP 200 with an ``errorBean``
    document for a record that is not open access, so the status code alone
    cannot tell a bundle from a refusal.
    """
    if response.content.startswith(_ZIP_MAGIC):
        return response.content
    message = f"Europe PMC answered no supplementary files for {path}"
    found = _ERR_MSG_RE.search(response.text)
    if found:
        message += f": {found.group(1).strip()}"
    error_class: type[NotFoundError] = (
        WithheldError if _ERROR_BEAN_RE.match(response.text) else NotFoundError
    )
    raise error_class(message, request=attached_request(response), response=response)


# The error wrapper the XML routes answer for misses is rooted in an
# (optionally prefixed) ``fullTextXMLBean`` element. JATS article and book
# XML never use that element name, so a ``<message>`` inside a real document
# is content, not a miss.
_WRAPPER_ROOT_RE = re.compile(
    r"^(?:\s|<\?[^>]*\?>)*<(?:[A-Za-z_][\w.-]*:)?fullTextXMLBean(?=[\s>/])"
)
_MESSAGE_RE = re.compile(r"<message>(.*?)</message>", re.DOTALL)
_OPEN_ACCESS_RE = re.compile(r"<isOpenAccess>(.*?)</isOpenAccess>", re.DOTALL)
_ZIP_MAGIC = b"PK\x03\x04"
_ERR_MSG_RE = re.compile(r"<errMsg>(.*?)</errMsg>", re.DOTALL)
# The supplementary files route answers a refusal as an XML document rooted
# in an ``errorBean`` element, with HTTP 200.
_ERROR_BEAN_RE = re.compile(
    r"^(?:\s|<\?[^>]*\?>)*<(?:[A-Za-z_][\w.-]*:)?errorBean(?=[\s>/])"
)


class _ArticleListResource(EuropePmcResource[Any]):
    """Internal list client bound to one article sub-route."""

    def __init__(
        self,
        owner: ArticlesResource,
        id: str,
        sub_path: str,
        *,
        model: type[BaseModel],
    ) -> None:
        source, bare = split_article_id(str(id))
        super().__init__(
            owner._client,
            path=f"{quote(source, safe='')}/{quote(bare, safe='')}/{sub_path}",
            dialect=EUROPEPMC_LIST_DIALECT,
        )
        self.model = model


__all__ = ["ResultType", "ArticlesResource", "split_article_id"]
