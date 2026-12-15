"""Async arXiv client; the single source of truth for the sync twin."""

import logging
from functools import cached_property
from typing import override

import httpx

from bibliofabric import BaseApiClient
from bibliofabric._async.oai import OaiPmhResource
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import ArxivSettings
from ..dialect import ARXIV_API_BASE_URL, ARXIV_OAI_BASE_URL, ARXIV_OAI_ENDPOINT
from ..unwrapper import ArxivUnwrapper
from .query import QueryResource, _parse_feed

logger = logging.getLogger(__name__)


class _ArxivOaiClient(BaseApiClient):
    """Client for the OAI-PMH host (``oaipmh.arxiv.org``).

    The OAI host is a different machine from the query API host and
    answers OAI-PMH XML, not Atom, so it gets its own client without the
    Atom ``Accept`` header. Settings and the limiter are shared with the
    main client, which keeps the whole arXiv client at one request every
    three seconds across both hosts, as the arXiv terms of use ask.
    """

    def __init__(
        self,
        settings: ArxivSettings | None = None,
        *,
        limiter: object | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        super().__init__(
            base_url=ARXIV_OAI_BASE_URL,
            settings=resolve_settings(settings, ArxivSettings),
            http_client=http_client,
            cache=cache,
        )
        if limiter is not None:
            self._limiter = limiter
        logger.debug("%s initialized.", type(self).__name__)


class ArxivClient(BaseApiClient):
    """Client for the arXiv API (``https://export.arxiv.org/api``) and the
    OAI-PMH service on ``https://oaipmh.arxiv.org/oai``.

    The API needs no credentials and answers Atom XML, which the client
    parses into :class:`bibliofabric.arxiv.ArxivEntry` models. Requests are paced at
    one every three seconds over one connection, as the arXiv terms of use
    ask.
    """

    def __init__(
        self,
        settings: ArxivSettings | None = None,
        *,
        mailto: str | None = None,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            mailto: Contact address for the ``User-Agent``; overrides the
                ``mailto`` value of ``settings``.
            base_url: API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(settings, ArxivSettings, mailto=mailto)
        self._own_settings = resolved
        super().__init__(
            base_url=base_url or ARXIV_API_BASE_URL,
            settings=resolved,
            unwrapper=ArxivUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the Atom representation."""
        return {"Accept": "application/atom+xml"}

    def _parse_body(self, response: httpx.Response) -> dict:
        """Parse the Atom feed of ``response`` into a dict of feed parts."""
        return _parse_feed(response)

    @cached_property
    def query(self) -> QueryResource:
        """The ``/query`` route: search, lookup by id, and paging."""
        return QueryResource(self)

    @cached_property
    def _oai_client(self) -> _ArxivOaiClient:
        """The second-host OAI-PMH client, sharing settings and limiter."""
        return _ArxivOaiClient(
            settings=self._own_settings, limiter=self._limiter, cache=self._cache
        )

    @cached_property
    def oai(self) -> OaiPmhResource:
        """The OAI-PMH harvester for ``https://oaipmh.arxiv.org/oai``."""
        return OaiPmhResource(self._oai_client, endpoint=ARXIV_OAI_ENDPOINT)

    @override
    async def aclose(self) -> None:
        """Close the HTTP clients of both hosts when owned."""
        oai_client = self.__dict__.get("_oai_client")
        try:
            await super().aclose()
        finally:
            if oai_client is not None:
                await oai_client.aclose()


__all__ = ["ArxivClient", "_ArxivOaiClient"]
