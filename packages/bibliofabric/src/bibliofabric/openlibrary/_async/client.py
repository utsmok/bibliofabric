"""Async Open Library client; the single source of truth for the sync twin."""

import logging
from functools import cached_property
from typing import override

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import OpenLibrarySettings
from ..dialect import COVERS_BASE_URL, COVERS_HOST, OPENLIBRARY_BASE_URL
from ..unwrapper import OpenLibraryUnwrapper
from .covers import CoversResource
from .resources import (
    AuthorsResource,
    BooksResource,
    EditionsResource,
    SubjectsResource,
    WorksResource,
)

logger = logging.getLogger(__name__)


class OpenLibraryClient(BaseApiClient):
    """Client for the Open Library read API.

    The API needs no credentials. The client sends a descriptive
    ``User-Agent`` built from the package metadata; ``mailto`` adds the
    contact address to it, which Open Library asks for and which lifts the
    documented pace from 1 to 3 requests per second. Requests to the
    covers service run in their own rate class because that host sets its
    own limits.
    """

    def __init__(
        self,
        settings: OpenLibrarySettings | None = None,
        *,
        mailto: str | None = None,
        base_url: str | None = None,
        covers_base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            mailto: Contact address; overrides the settings value and lands
                in the ``User-Agent``.
            base_url: API base URL override (testing).
            covers_base_url: Covers service base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(settings, OpenLibrarySettings, mailto=mailto)
        super().__init__(
            base_url=base_url or OPENLIBRARY_BASE_URL,
            settings=resolved,
            unwrapper=OpenLibraryUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        self._covers_base_url = covers_base_url or COVERS_BASE_URL
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @override
    def _rate_class(self, request: httpx.Request) -> str:
        """Pace requests to the covers service in their own class."""
        return "covers" if request.url.host == COVERS_HOST else "default"

    @cached_property
    def works(self) -> WorksResource:
        """The works resource: search index and work records."""
        return WorksResource(self)

    @cached_property
    def editions(self) -> EditionsResource:
        """The editions resource: edition records by OLID."""
        return EditionsResource(self)

    @cached_property
    def authors(self) -> AuthorsResource:
        """The authors resource: search index, author records, author works."""
        return AuthorsResource(self)

    @cached_property
    def books(self) -> BooksResource:
        """The books resource: ISBN lookups."""
        return BooksResource(self)

    @cached_property
    def subjects(self) -> SubjectsResource:
        """The subjects resource: subject index and subject pages."""
        return SubjectsResource(self)

    @cached_property
    def covers(self) -> CoversResource:
        """The covers service: URL builders and image downloads."""
        return CoversResource(self)


__all__ = ["OpenLibraryClient"]
