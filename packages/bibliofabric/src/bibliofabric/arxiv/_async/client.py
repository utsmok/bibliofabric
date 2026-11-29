"""Async arXiv client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.config import resolve_settings

from ..config import ArxivSettings
from ..dialect import ARXIV_API_BASE_URL
from ..unwrapper import ArxivUnwrapper
from .query import QueryResource, _parse_feed

logger = logging.getLogger(__name__)


class ArxivClient(BaseApiClient):
    """Client for the arXiv API (``https://export.arxiv.org/api``).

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
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            mailto: Contact address for the ``User-Agent``; overrides the
                ``mailto`` value of ``settings``.
            base_url: API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
        """
        resolved = resolve_settings(settings, ArxivSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or ARXIV_API_BASE_URL,
            settings=resolved,
            unwrapper=ArxivUnwrapper(),
            http_client=http_client,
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


__all__ = ["ArxivClient"]
