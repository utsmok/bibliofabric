"""Async Figshare client; the single source of truth for the sync twin."""

import logging
from functools import cached_property
from typing import override

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.auth import HeaderAuth, NoAuth
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import FigshareSettings
from ..dialect import FIGSHARE_API_BASE_URL
from .articles import ArticlesResource
from .collections import CollectionsResource
from .projects import ProjectsResource
from .vocabularies import (
    AltmetricInstitutionsResource,
    CategoriesResource,
    InstitutionsResource,
    ItemTypesResource,
    LicensesResource,
)

logger = logging.getLogger(__name__)


class FigshareClient(BaseApiClient):
    """Client for the Figshare REST API v2.

    Public reads need no credentials. With ``api_token`` set the client
    sends ``Authorization: token`` on every request, which unlocks private
    item reads; the write routes stay out of scope. The client sends
    ``Accept: application/json`` and a ``User-Agent`` on every request and
    paces itself under the one request per second Figshare asks for.

    Credentials resolve in the constructor: an explicit ``api_token`` or
    ``mailto`` argument wins, then :class:`FigshareSettings`.
    """

    def __init__(
        self,
        settings: FigshareSettings | None = None,
        *,
        api_token: str | None = None,
        mailto: str | None = None,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            api_token: Figshare personal token; overrides the settings value.
                Pass ``""`` to force anonymous access even when the settings
                carry a token.
            mailto: Contact address; overrides the settings value and lands
                in the ``User-Agent``.
            base_url: API base URL of another Figshare installation, such as
                ``https://data.4tu.nl/v2/`` for 4TU.ResearchData.
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(settings, FigshareSettings, mailto=mailto)
        raw_token = (
            resolved.api_token.get_secret_value()
            if api_token is None and resolved.api_token is not None
            else (api_token or "")
        )
        token = raw_token.strip() or None
        super().__init__(
            base_url=base_url or FIGSHARE_API_BASE_URL,
            settings=resolved,
            auth=HeaderAuth("Authorization", f"token {token}") if token else NoAuth(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @override
    def _rate_class(self, request: httpx.Request) -> str:
        """Pace every route in the default class.

        Figshare sets no per-route limits and asks for one request per
        second across the board.
        """
        del request
        return "default"

    @cached_property
    def articles(self) -> ArticlesResource:
        """The articles resource client (every item kind, datasets included)."""
        return ArticlesResource(self)

    @cached_property
    def collections(self) -> CollectionsResource:
        """The collections resource client."""
        return CollectionsResource(self)

    @cached_property
    def projects(self) -> ProjectsResource:
        """The projects resource client."""
        return ProjectsResource(self)

    @cached_property
    def categories(self) -> CategoriesResource:
        """The categories resource client."""
        return CategoriesResource(self)

    @cached_property
    def licenses(self) -> LicensesResource:
        """The licenses resource client."""
        return LicensesResource(self)

    @cached_property
    def item_types(self) -> ItemTypesResource:
        """The item types resource client."""
        return ItemTypesResource(self)

    @cached_property
    def altmetric_institutions(self) -> AltmetricInstitutionsResource:
        """The altmetric institutions resource client."""
        return AltmetricInstitutionsResource(self)

    @cached_property
    def institutions(self) -> InstitutionsResource:
        """The institutions resource client (public article filter)."""
        return InstitutionsResource(self)


__all__ = ["FigshareClient"]
