"""Clients for the per-article Europe PMC routes."""

import re
from collections.abc import Mapping
from typing import Any, override
from urllib.parse import quote

from pydantic import BaseModel

from bibliofabric import attached_request, unsupported_operation, validate_model
from bibliofabric.exceptions import ConfigurationError, NotFoundError
from bibliofabric.ids import normalize_pmcid, normalize_pmid
from bibliofabric.paging import Page

from ..models import (
    Citation,
    DatabaseLink,
    DataLinksResponse,
    EvaluationsResponse,
    LabsLinksResponse,
    SearchResult,
    StatusUpdateResponse,
    XmlDocument,
)
from .resources import EUROPEPMC_LIST_DIALECT, EuropePmcResource

_PMID_URL_HOSTS = (
    "pubmed.ncbi.nlm.nih.gov/",
    "www.ncbi.nlm.nih.gov/pubmed/",
)
_PMC_URL_HOSTS = (
    "pmc.ncbi.nlm.nih.gov/articles/",
    "www.ncbi.nlm.nih.gov/pmc/articles/",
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
            ``client.search.search(query="EXT_ID:23903748")``.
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
            f"source-less id with client.search.search(query='EXT_ID:{text}')."
        )
    source = source.strip().upper()
    if not source or not bare.strip():
        raise ConfigurationError(
            f"Europe PMC article ids must name their source, as in "
            f"'MED:23903748' or 'PMC13810549', got {text!r}. Search a "
            f"source-less id with client.search.search(query='EXT_ID:{text}')."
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


class ArticlesResource(EuropePmcResource[SearchResult]):
    """Client for the article routes: ``/article/{source}/{id}`` and friends.

    ``get("MED:23903748")`` returns the ``resultType=core`` record. Ids
    accept the combined forms (``MED:23903748``, ``MED/23903748``), bare
    accessions such as ``PMC13810549``, and copied article URLs (Europe PMC,
    PubMed, and PubMed Central links). The sibling routes (references,
    citations, database links, XML full text, and more) hang off the same
    resource as named methods; the list routes reuse the framework paging
    support. The ``/article`` path itself serves no query route, so the
    framework search entry points are disabled; ``client.search`` runs
    queries.
    """

    path = "article"
    model = SearchResult
    batch_size = 0

    # The /article path serves no query route; search lives on client.search.
    search = unsupported_operation("search", use="client.search.search(query=...)")
    iterate = unsupported_operation("iterate", use="client.search.iterate(query=...)")
    collect = unsupported_operation("collect", use="client.search.collect(query=...)")
    first = unsupported_operation("first", use="client.search.first(query=...)")
    count = unsupported_operation("count", use="client.search.count(query=...)")

    @override
    def _item_path(self, id: str | int) -> str:
        """Return ``article/{source}/{id}`` for a combined article id."""
        source, bare = split_article_id(str(id))
        return f"{self.path}/{quote(source, safe='')}/{quote(bare, safe='')}"

    @override
    async def get(
        self,
        id: str | int,
        *,
        params: Mapping[str, Any] | None = None,
        **kwargs: Any,
    ) -> SearchResult:
        """Fetch one article record as ``resultType=core``."""
        merged: dict[str, Any] = {"format": "json", "resultType": "core"}
        if params:
            merged.update(params)
        return await super().get(id, params=merged, **kwargs)

    async def full_text_xml(self, id: str) -> XmlDocument:
        """Return the JATS full text of an open access article as text.

        ``id`` is a bare Europe PMC id such as ``PMC13810549`` (a PMCID),
        or a combined id such as ``MED:23903748`` / ``MED/23903748``. The
        route answers 404 for articles without open access full text.
        """
        return await self._fetch_xml(f"{_id_path(id)}/fullTextXML")

    async def book_xml(self, id: str) -> XmlDocument:
        """Return the book XML of an open access bookshelf entry.

        ``id`` is the Europe PMC NBK accession (for example ``NBK32884``),
        the book's metadata PMID, or a combined id such as
        ``PMC:PMC4221854``. For a valid id without open access XML the
        API answers HTTP 200 with a wrapper document; the client raises
        :class:`NotFoundError` for that answer.
        """
        return await self._fetch_xml(f"{_id_path(id)}/bookXML")

    async def supplementary_files(
        self, id: str, *, include_inline_image: bool = False
    ) -> bytes:
        """Return the supplementary files bundle of an article (a ZIP archive).

        ``id`` is a bare Europe PMC id such as ``PMC13810549`` or a combined
        id such as ``MED:23903748``. Pass
        ``include_inline_image=True`` to also include the inline images of
        the article.
        """
        params: dict[str, str] = (
            {"includeInlineImage": "true"} if include_inline_image else {}
        )
        response = await self._client.request(
            "GET",
            f"{_id_path(id)}/supplementaryFiles",
            params=params or None,
            # The route answers 406 to ``application/octet-stream``.
            headers={"Accept": "application/zip"},
        )
        return response.content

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
        inputs: list[dict[str, str]] = []
        for entry in [ids] if isinstance(ids, str) else list(ids):
            text = str(entry)
            if not text.strip():
                raise ConfigurationError(
                    "Europe PMC article ids must be non-empty, got an empty id."
                )
            if ":" in text or "/" in text:
                source_code, bare = split_article_id(text)
                inputs.append({"src": source_code, "extId": bare})
            elif source:
                inputs.append({"src": source.upper(), "extId": text})
            else:
                raise ConfigurationError(
                    f"Bare external id {text!r} needs a source= value "
                    "(for example source='PPR')."
                )
        response = await self._client.request(
            "POST",
            "status-update-search",
            params={"format": "json"},
            json={"ids": inputs},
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

    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when the article exists; 404 returns ``False``.

        Uses ``GET`` because the Europe PMC gateway answers ``HEAD`` with 405.
        """
        try:
            await self.get(id)
        except NotFoundError:
            return False
        return True

    async def _fetch_xml(self, path: str) -> XmlDocument:
        """Fetch an XML route and wrap the document text with its extras."""
        response = await self._client.request(
            "GET", path, headers={"Accept": "application/xml"}
        )
        text = response.text
        if _WRAPPER_ROOT_RE.match(text):
            document = _parse_xml_wrapper(text)
            raise NotFoundError(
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


# The error wrapper the XML routes answer for misses is rooted in an
# (optionally prefixed) ``fullTextXMLBean`` element. JATS article and book
# XML never use that element name, so a ``<message>`` inside a real document
# is content, not a miss.
_WRAPPER_ROOT_RE = re.compile(
    r"^(?:\s|<\?[^>]*\?>)*<(?:[A-Za-z_][\w.-]*:)?fullTextXMLBean(?=[\s>/])"
)
_MESSAGE_RE = re.compile(r"<message>(.*?)</message>", re.DOTALL)
_OPEN_ACCESS_RE = re.compile(r"<isOpenAccess>(.*?)</isOpenAccess>", re.DOTALL)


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


__all__ = ["ArticlesResource", "split_article_id"]
