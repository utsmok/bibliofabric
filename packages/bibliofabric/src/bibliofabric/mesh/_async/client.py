"""Async MeSH client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import MeshSettings
from ..dialect import MESH_BASE_URL
from .lookup import LookupResource
from .records import RecordsResource
from .sparql import SparqlResource

logger = logging.getLogger(__name__)


class MeshClient(BaseApiClient):
    """Client for the MeSH RDF API: lookups, records, and SPARQL.

    The API needs no credentials and serves every route from one host;
    the client sends ``Accept: application/json`` on every request (the
    record routes answer ``application/rdf+json`` regardless, and the
    SPARQL resource pins its own representation per call).
    """

    def __init__(
        self,
        settings: MeshSettings | None = None,
        *,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
        mailto: str | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            base_url: API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
            mailto: Contact address appended to the ``User-Agent``; an
                explicit value overrides the settings ``mailto``.
        """
        resolved = resolve_settings(settings, MeshSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or MESH_BASE_URL,
            settings=resolved,
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @cached_property
    def lookup(self) -> LookupResource:
        """The ``/lookup`` routes: labels to resource URIs, and back."""
        return LookupResource(self)

    @cached_property
    def records(self) -> RecordsResource:
        """The ``/{id}.json`` record routes."""
        return RecordsResource(self)

    @cached_property
    def sparql(self) -> SparqlResource:
        """The SPARQL endpoint at ``/sparql``."""
        return SparqlResource(self)


__all__ = ["MeshClient"]
