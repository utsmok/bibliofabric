"""Async Mir@bel client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import MirabelSettings
from ..dialect import MIRABEL_API_BASE_URL
from ..unwrapper import MirabelUnwrapper
from .mes import MesResource
from .resources import (
    AccesResource,
    EditeursResource,
    RevuesResource,
    ThemesResource,
    TitresResource,
)

logger = logging.getLogger(__name__)


class MirabelClient(BaseApiClient):
    """Client for the Mir@bel API, version 1.

    Every route reads without credentials. A partner key (settings field
    ``partner_key``, environment ``MIRABEL_PARTNER_KEY``) unlocks the
    ``/mes/`` routes on ``client.mes`` and the partner-scoped fields of the
    access routes. The client sends ``Accept: application/json`` on every
    request and paces itself at half of the requested two requests per
    second by default.
    """

    def __init__(
        self,
        settings: MirabelSettings | None = None,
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
        resolved = resolve_settings(settings, MirabelSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or MIRABEL_API_BASE_URL,
            settings=resolved,
            unwrapper=MirabelUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @property
    def _redacted_query_params(self) -> frozenset[str]:
        """Redact the ``partenaire`` query parameter from logs and error URLs."""
        return frozenset({"partenaire"})

    @cached_property
    def titres(self) -> TitresResource:
        """The titles resource: search and detail."""
        return TitresResource(self)

    @cached_property
    def revues(self) -> RevuesResource:
        """The journals resource: publication history by id."""
        return RevuesResource(self)

    @cached_property
    def editeurs(self) -> EditeursResource:
        """The publishers resource: detail by id or IdRef."""
        return EditeursResource(self)

    @cached_property
    def acces(self) -> AccesResource:
        """The online-access resource: access lists by journal or title."""
        return AccesResource(self)

    @cached_property
    def themes(self) -> ThemesResource:
        """The subject-taxonomy resource."""
        return ThemesResource(self)

    @cached_property
    def mes(self) -> MesResource:
        """The partner-scoped routes; they need a partner key."""
        return MesResource(self)


__all__ = ["MirabelClient"]
