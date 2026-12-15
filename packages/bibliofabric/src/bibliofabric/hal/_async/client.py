"""Async HAL client; the single source of truth for the sync twin."""

import logging
from functools import cached_property
from urllib.parse import quote

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings
from bibliofabric.exceptions import ConfigurationError

from ..config import HalSettings
from ..unwrapper import HalUnwrapper
from .doctypes import DocumentTypesResource
from .documents import DocumentsResource
from .references import (
    AuthorsResource,
    DomainsResource,
    InstancesResource,
    JournalsResource,
    MetadatasResource,
    ProjectsResource,
    StructuresResource,
)
from .resources import HAL_API_BASE_URL

logger = logging.getLogger(__name__)


class HalClient(BaseApiClient):
    """Client for the HAL search and referential API.

    The API needs no credentials. The client sends ``Accept:
    application/json`` on every request and ``wt=json`` on every route.
    """

    def __init__(
        self,
        settings: HalSettings | None = None,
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
        resolved = resolve_settings(settings, HalSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or HAL_API_BASE_URL,
            settings=resolved,
            unwrapper=HalUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @cached_property
    def documents(self) -> DocumentsResource:
        """The ``/search/`` document index."""
        return DocumentsResource(self)

    def _documents_in(self, kind: str, code: str) -> DocumentsResource:
        """Return the document index of one portal or collection.

        The code is lowercase for a portal (``tel``, ``hal``) and carries an
        uppercase letter for a collection (``FRANCE-GRILLES``); upstream
        reads that case after ``/search/`` to pick the index.
        """
        cleaned = code.strip()
        if not cleaned:
            raise ConfigurationError(f"{kind} code must not be blank.")
        if kind == "portal" and cleaned != cleaned.lower():
            raise ConfigurationError(f"portal codes are lowercase, got {code!r}.")
        if kind == "collection" and cleaned == cleaned.lower():
            raise ConfigurationError(
                f"collection codes carry an uppercase letter, got {code!r}."
            )
        return DocumentsResource(self, path=f"search/{quote(cleaned, safe='')}")

    def in_portal(self, code: str) -> DocumentsResource:
        """Return the document index of one portal instance.

        The code is lowercase (``tel``, ``hal``); the case after
        ``/search/`` decides between portal and collection upstream.
        """
        return self._documents_in("portal", code)

    def in_collection(self, code: str) -> DocumentsResource:
        """Return the document index of one collection.

        The code is uppercase (``FRANCE-GRILLES``); the case after
        ``/search/`` decides between portal and collection upstream.
        """
        return self._documents_in("collection", code)

    @cached_property
    def structures(self) -> StructuresResource:
        """The ``/ref/structure`` research structures."""
        return StructuresResource(self)

    @cached_property
    def journals(self) -> JournalsResource:
        """The ``/ref/journal`` journals."""
        return JournalsResource(self)

    @cached_property
    def authors(self) -> AuthorsResource:
        """The ``/ref/author`` author references."""
        return AuthorsResource(self)

    @cached_property
    def domains(self) -> DomainsResource:
        """The ``/ref/domain`` HAL domains."""
        return DomainsResource(self)

    @cached_property
    def instances(self) -> InstancesResource:
        """The ``/ref/instance`` portal instances."""
        return InstancesResource(self)

    @cached_property
    def anr_projects(self) -> ProjectsResource:
        """The ``/ref/anrproject`` ANR funding projects."""
        return ProjectsResource(self)

    @cached_property
    def european_projects(self) -> ProjectsResource:
        """The ``/ref/europeanproject`` European funding projects."""
        return ProjectsResource(self, path="ref/europeanproject")

    @cached_property
    def metadata(self) -> MetadatasResource:
        """The ``/ref/metadatalist`` metadata value tables."""
        return MetadatasResource(self)

    @cached_property
    def document_types(self) -> DocumentTypesResource:
        """The ``/ref/doctype`` document type table."""
        return DocumentTypesResource(self)


__all__ = ["HalClient"]
