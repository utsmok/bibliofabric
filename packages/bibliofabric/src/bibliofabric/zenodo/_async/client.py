"""Async Zenodo client; the single source of truth for the sync twin."""

import logging
from functools import cached_property
from typing import override

import httpx
from pydantic import SecretStr

from bibliofabric import BaseApiClient
from bibliofabric._async.oai import OaiPmhResource
from bibliofabric.auth import (
    AuthStrategy,
    ClientCredentialsAuth,
    NoAuth,
    StaticTokenAuth,
)
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import ZenodoSettings
from ..dialect import (
    ZENODO_API_BASE_URL,
    ZENODO_OAI_ERROR_STATUS,
    ZENODO_OAI_PATH,
    ZENODO_OAUTH_TOKEN_PATH,
    ZENODO_SEARCH_RATE_CLASS,
    dialect_for,
    is_search_route,
)
from ..unwrapper import ZenodoUnwrapper
from .communities import CommunitiesResource
from .depositions import DepositionsResource
from .records import RecordsResource
from .vocabularies import VocabulariesResource

logger = logging.getLogger(__name__)


def _secret_value(raw: str | SecretStr | None) -> str | None:
    if raw is None:
        return None
    text = raw.get_secret_value() if isinstance(raw, SecretStr) else raw
    return text.strip() or None


class ZenodoClient(BaseApiClient):
    """Client for the Zenodo REST API, deposit API, and OAI-PMH endpoint.

    Public reads need no credentials. Authenticate with either a personal
    ``api_token`` (``ZENODO_API_TOKEN``) or confidential OAuth2
    ``client_credentials`` (``ZENODO_OAUTH_CLIENT_ID`` and
    ``ZENODO_OAUTH_CLIENT_SECRET``, defaulting to scope
    ``deposit:write deposit:actions``). Authenticated clients allow the
    larger page size of 100 and can manage depositions via
    :attr:`depositions`.

    Credentials resolve in order: explicit ``auth_strategy``, explicit
    ``api_token`` (pass ``""`` to force anonymous access), explicit
    ``oauth_client_id`` + ``oauth_client_secret``, settings ``api_token``,
    settings OAuth client credentials, then :class:`NoAuth`.
    """

    def __init__(
        self,
        settings: ZenodoSettings | None = None,
        *,
        api_token: str | None = None,
        oauth_client_id: str | None = None,
        oauth_client_secret: str | SecretStr | None = None,
        oauth_scope: str | None = None,
        auth_strategy: AuthStrategy | None = None,
        mailto: str | None = None,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            api_token: Zenodo personal access token; overrides settings.
                Pass ``""`` to force anonymous access even when settings
                carry credentials.
            oauth_client_id: OAuth2 client id for ``client_credentials`` grant.
            oauth_client_secret: OAuth2 client secret for ``client_credentials``.
            oauth_scope: OAuth2 scope (defaults to ``deposit:write deposit:actions``).
            auth_strategy: Prebuilt auth strategy; overrides all credential args.
            mailto: Contact address; overrides the settings value and lands
                in the ``User-Agent``.
            base_url: API base URL override (testing or Zenodo sandbox).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(settings, ZenodoSettings, mailto=mailto)
        effective_base = base_url or ZENODO_API_BASE_URL
        token_url = str(
            httpx.URL(effective_base).copy_with(path=ZENODO_OAUTH_TOKEN_PATH)
        )
        auth: AuthStrategy
        authed = False

        if auth_strategy is not None:
            auth = auth_strategy
            authed = not isinstance(auth_strategy, NoAuth)
        elif api_token is not None:
            token = _secret_value(api_token)
            auth = StaticTokenAuth(token) if token else NoAuth()
            authed = token is not None
        elif oauth_client_id is not None or oauth_client_secret is not None:
            cid = _secret_value(oauth_client_id)
            csec = _secret_value(oauth_client_secret)
            scope = oauth_scope if oauth_scope is not None else resolved.oauth_scope
            if cid and csec:
                auth = ClientCredentialsAuth(
                    cid,
                    csec,
                    token_url,
                    scope=scope or None,
                    token_auth_method="post",
                    user_agent=resolved.effective_user_agent(),
                    timeout=resolved.timeout,
                )
                authed = True
            else:
                auth = NoAuth()
        elif (settings_token := _secret_value(resolved.api_token)) is not None:
            auth = StaticTokenAuth(settings_token)
            authed = True
        elif (cid := _secret_value(resolved.oauth_client_id)) is not None and (
            csec := _secret_value(resolved.oauth_client_secret)
        ) is not None:
            scope = oauth_scope if oauth_scope is not None else resolved.oauth_scope
            auth = ClientCredentialsAuth(
                cid,
                csec,
                token_url,
                scope=scope or None,
                token_auth_method="post",
                user_agent=resolved.effective_user_agent(),
                timeout=resolved.timeout,
            )
            authed = True
        else:
            auth = NoAuth()

        super().__init__(
            base_url=effective_base,
            settings=resolved,
            unwrapper=ZenodoUnwrapper(),
            auth=auth,
            http_client=http_client,
            cache=cache,
        )
        self._dialect = dialect_for("authed" if authed else None)
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @override
    def _rate_class(self, request: httpx.Request) -> str:
        """Pace the two search routes in their own class."""
        if is_search_route(request.url.path, httpx.URL(self.base_url).path):
            return ZENODO_SEARCH_RATE_CLASS
        return "default"

    @cached_property
    def records(self) -> RecordsResource:
        """The records resource client."""
        return RecordsResource(self, dialect=self._dialect)

    @cached_property
    def depositions(self) -> DepositionsResource:
        """The depositions resource client (``/deposit/depositions``)."""
        return DepositionsResource(self)

    @cached_property
    def communities(self) -> CommunitiesResource:
        """The communities resource client."""
        return CommunitiesResource(self, dialect=self._dialect)

    @cached_property
    def vocabularies(self) -> VocabulariesResource:
        """The vocabularies resource client."""
        return VocabulariesResource(self, dialect=self._dialect)

    @cached_property
    def oai(self) -> OaiPmhResource:
        """The OAI-PMH harvester for ``https://zenodo.org/oai2d``."""
        endpoint = str(httpx.URL(self.base_url).copy_with(path=ZENODO_OAI_PATH))
        return OaiPmhResource(
            self, endpoint=endpoint, error_status=ZENODO_OAI_ERROR_STATUS
        )


__all__ = ["ZenodoClient"]
