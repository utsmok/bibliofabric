"""Async PubTator 3 client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import PubtatorSettings
from ..dialect import PUBTATOR_API_BASE_URL
from ..unwrapper import PubtatorUnwrapper
from .documents import DocumentsResource
from .entities import EntitiesResource
from .export import ExportResource
from .relations import RelationsResource

logger = logging.getLogger(__name__)


class PubtatorClient(BaseApiClient):
    """Client for the PubTator 3 API, the NCBI text-mining service.

    The client answers JSON everywhere except the plaintext export formats.
    The API needs no key; it asks callers to stay at 3 requests per second,
    which the default settings pace. Requests to ``/search/`` carry ``Accept:
    application/json``; the plaintext export formats answer
    ``text/plain`` regardless.
    """

    def __init__(
        self,
        settings: PubtatorSettings | None = None,
        *,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            base_url: API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(settings, PubtatorSettings)
        super().__init__(
            base_url=base_url or PUBTATOR_API_BASE_URL,
            settings=resolved,
            unwrapper=PubtatorUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @cached_property
    def documents(self) -> DocumentsResource:
        """The ``/search/`` resource: annotated publication search."""
        return DocumentsResource(self)

    @cached_property
    def export(self) -> ExportResource:
        """The ``/publications/export/`` resource: BioC annotations by PMID."""
        return ExportResource(self)

    @cached_property
    def entities(self) -> EntitiesResource:
        """The ``/entity/autocomplete/`` resource: entity lookup."""
        return EntitiesResource(self)

    @cached_property
    def relations(self) -> RelationsResource:
        """The ``/relations`` resource: typed relations between entities."""
        return RelationsResource(self)


__all__ = ["PubtatorClient"]
