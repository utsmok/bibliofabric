"""Async Dryad client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx
from pydantic import SecretStr

from bibliofabric import BaseApiClient
from bibliofabric.auth import ClientCredentialsAuth, NoAuth
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings
from bibliofabric.exceptions import ConfigurationError

from ..config import DryadSettings
from ..dialect import DRYAD_API_BASE_URL, DRYAD_OAUTH_TOKEN_URL
from ..unwrapper import DryadUnwrapper
from .datasets import DatasetsResource
from .files import FilesResource
from .reports import ReportsResource
from .versions import VersionsResource

logger = logging.getLogger(__name__)


class DryadClient(BaseApiClient):
    """Client for the Dryad API v2.

    Public metadata reads need no credentials: the client reads
    anonymously and paces itself to the documented 30 requests per
    minute of unauthenticated callers (one request every 2 seconds).
    With ``client_id`` and ``client_secret`` set (Dryad application
    credentials, also via ``DRYAD_CLIENT_ID`` and ``DRYAD_CLIENT_SECRET``),
    the client fetches a bearer token through the OAuth2
    client-credentials flow; the token lifts the rate limit and is
    required by the three download routes. The client sends
    ``Accept: application/json`` and a ``User-Agent`` on every request.

    Credentials resolve in the constructor: an explicit ``client_id`` or
    ``client_secret`` argument wins over the settings.
    """

    def __init__(
        self,
        settings: DryadSettings | None = None,
        *,
        client_id: str | None = None,
        client_secret: str | None = None,
        mailto: str | None = None,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            client_id: Dryad OAuth2 application id; overrides the settings.
            client_secret: Dryad OAuth2 application secret; overrides the
                settings. Pass ``""`` together with a ``client_id`` to force
                anonymous access.
            mailto: Contact address; overrides the settings value and lands
                in the ``User-Agent``.
            base_url: API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(
            settings,
            DryadSettings,
            mailto=mailto,
            client_id=client_id,
            client_secret=(
                SecretStr(client_secret) if client_secret is not None else None
            ),
        )
        raw_id = (resolved.client_id or "").strip()
        raw_secret = (
            resolved.client_secret.get_secret_value().strip()
            if resolved.client_secret is not None
            else ""
        )
        if raw_id and raw_secret:
            auth = ClientCredentialsAuth(
                raw_id,
                raw_secret,
                DRYAD_OAUTH_TOKEN_URL,
                timeout=resolved.timeout,
                user_agent=resolved.effective_user_agent(),
            )
        elif raw_id or raw_secret:
            raise ConfigurationError(
                "Dryad credentials are incomplete: set both client_id and "
                "client_secret, or neither."
            )
        else:
            auth = NoAuth()
        super().__init__(
            base_url=base_url or DRYAD_API_BASE_URL,
            settings=resolved,
            unwrapper=DryadUnwrapper(),
            auth=auth,
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @cached_property
    def datasets(self) -> DatasetsResource:
        """The datasets resource: browse, search, versions, and downloads."""
        return DatasetsResource(self)

    @cached_property
    def versions(self) -> VersionsResource:
        """The versions resource: one version and its files."""
        return VersionsResource(self)

    @cached_property
    def files(self) -> FilesResource:
        """The files resource: metadata, digest lookup, and downloads."""
        return FilesResource(self)

    @cached_property
    def reports(self) -> ReportsResource:
        """The reports resource: the scheduled CSV reports."""
        return ReportsResource(self)


__all__ = ["DryadClient"]
