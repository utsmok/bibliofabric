"""Async re3data client; the single source of truth for the sync twin."""

import logging
from functools import cached_property
from typing import override
from xml.etree import ElementTree

import httpx

from bibliofabric import BaseApiClient, decode_xml
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings
from bibliofabric.exceptions import APIError

from ..config import Re3dataSettings
from ..dialect import RE3DATA_API_BASE_URL
from ..record import _local, parse_repository, parse_repository_list
from ..unwrapper import Re3dataUnwrapper
from .resources import RepositoriesResource, RepositoryResource

logger = logging.getLogger(__name__)


class Re3dataClient(BaseApiClient):
    """Client for the re3data API, schema 4.0 (``/api/v40``).

    Every route is public, so there are no credentials. The client asks for
    XML on every request and paces requests at two per second on one
    connection.
    """

    def __init__(
        self,
        settings: Re3dataSettings | None = None,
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
            mailto: Contact address for the ``User-Agent``; overrides the
                ``mailto`` value of ``settings``.
        """
        resolved = resolve_settings(settings, Re3dataSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or RE3DATA_API_BASE_URL,
            settings=resolved,
            unwrapper=Re3dataUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the XML representation."""
        return {"Accept": "application/xml"}

    @override
    def _parse_body(self, response: httpx.Response) -> dict:
        """Parse the XML body of ``response`` into a dict of records."""
        root = decode_xml(response)
        try:
            if _local(root.tag) == "list":
                return parse_repository_list(root)
            return parse_repository(root)
        except ElementTree.ParseError as error:
            raise APIError(
                f"re3data answered with an unexpected XML shape: {error}",
                response=response,
            ) from None

    @cached_property
    def repositories(self) -> RepositoriesResource:
        """The ``/repositories`` route: filtered search over summaries."""
        return RepositoriesResource(self)

    @cached_property
    def repository(self) -> RepositoryResource:
        """The ``/repository/{id}`` route: one full repository description."""
        return RepositoryResource(self)


__all__ = ["Re3dataClient"]
