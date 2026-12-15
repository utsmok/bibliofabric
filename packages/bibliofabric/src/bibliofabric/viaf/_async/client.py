"""Async VIAF client; the single source of truth for the sync twin."""

import logging
from functools import cached_property
from typing import Any

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import ViafSettings
from ..dialect import VIAF_API_BASE_URL
from .clusters import BriefClustersResource, ClustersResource
from .suggest import SuggestResource

logger = logging.getLogger(__name__)


class ViafClient(BaseApiClient):
    """Client for the VIAF API at ``https://viaf.org/viaf``.

    The API needs no credentials. The client sends
    ``Accept: application/xml`` on every request, because the cluster and
    search routes answer content-negotiated XML; the AutoSuggest resource
    overrides that with ``Accept: application/json`` per call. Without an
    ``Accept`` header the routes redirect 307 to the HTML site under
    ``/en/viaf/``.
    """

    def __init__(
        self,
        settings: ViafSettings | None = None,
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
        resolved = resolve_settings(settings, ViafSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or VIAF_API_BASE_URL,
            settings=resolved,
            unwrapper=_NullUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the XML representation."""
        return {"Accept": "application/xml"}

    @cached_property
    def clusters(self) -> ClustersResource:
        """The cluster resource: lookups by id, LCCN, and source id, plus search."""
        return ClustersResource(self)

    @cached_property
    def brief_clusters(self) -> BriefClustersResource:
        """The BriefVIAF search resource: minified clusters at 100 per page."""
        return BriefClustersResource(self)

    @cached_property
    def suggest(self) -> SuggestResource:
        """The AutoSuggest resource: fast name lookup."""
        return SuggestResource(self)


class _NullUnwrapper:
    """Placeholder unwrapper; every resource of this client parses its own bodies."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return ``body`` unchanged as a one-item list."""
        return [body] if isinstance(body, dict) else []

    def item(self, body: Any) -> dict[str, Any]:
        """Return ``body`` unchanged."""
        return body

    def total(self, body: Any) -> int | None:
        """Return ``None``; totals live in the parsed SRU envelope."""
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; cursors live in the parsed SRU envelope."""
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return an empty mapping."""
        return {}


__all__ = ["ViafClient"]
