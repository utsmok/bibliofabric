"""Async ORCID v3.0 client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx
from pydantic import SecretStr

from bibliofabric import BaseApiClient
from bibliofabric.auth import (
    AuthStrategy,
    ClientCredentialsAuth,
    NoAuth,
    StaticTokenAuth,
)
from bibliofabric.exceptions import ConfigurationError

from ..config import OrcidSettings, get_settings
from ..dialect import ORCID_API_BASE_URL, ORCID_READ_PUBLIC_SCOPE, ORCID_TOKEN_URL
from ..unwrapper import OrcidUnwrapper
from .resources import (
    ActivitiesClient,
    ExpandedSearchClient,
    PersonClient,
    RecordClient,
    SolrSearchClient,
)

logger = logging.getLogger(__name__)


def _resolve_auth(settings: OrcidSettings) -> AuthStrategy:
    """Pick the auth strategy: a held token, minted credentials, or none.

    Credential strings are stripped before the checks, so a whitespace-only
    value counts as unset.
    """
    access_token = (
        settings.access_token.get_secret_value().strip()
        if settings.access_token is not None
        else ""
    )
    client_id = (settings.client_id or "").strip()
    client_secret = (
        settings.client_secret.get_secret_value().strip()
        if settings.client_secret is not None
        else ""
    )
    if access_token:
        return StaticTokenAuth(access_token)
    if client_id and client_secret:
        return ClientCredentialsAuth(
            client_id,
            client_secret,
            ORCID_TOKEN_URL,
            scope=ORCID_READ_PUBLIC_SCOPE,
            token_auth_method="post",
            user_agent=settings.effective_user_agent(),
            timeout=settings.timeout,
        )
    if client_id or client_secret:
        raise ConfigurationError(
            "Both 'client_id' and 'client_secret' must be set to mint an ORCID token."
        )
    return NoAuth()


class OrcidClient(BaseApiClient):
    """Client for the ORCID Public API v3.0.

    Reads need no credentials. The client sends ``Accept: application/json``
    on every request; methods such as
    :meth:`RecordClient.representation` ask for another representation and
    return the body as text. A token lifts the public API daily read quota
    from 25,000 to 100,000 reads (registered public API clients only).
    ``settings.access_token`` travels as a bearer header. Without it, a
    ``settings.client_id`` and ``settings.client_secret`` pair mints a
    ``/read-public`` token at ``https://orcid.org/oauth/token`` on the first
    request and reuses it; a 401 mints a new one. Setting only one of the
    pair raises :class:`ConfigurationError`. The constructor accepts
    ``access_token``, ``client_id``, ``client_secret``, and ``mailto`` as
    keyword shortcuts; an explicit value overrides the settings entry.
    """

    def __init__(
        self,
        settings: OrcidSettings | None = None,
        *,
        access_token: str | None = None,
        client_id: str | None = None,
        client_secret: str | None = None,
        mailto: str | None = None,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            access_token: Held ORCID token; overrides the settings value. It
                wins over ``client_id``/``client_secret`` when both are set.
            client_id: Public API client id for minting a ``/read-public``
                token; overrides the settings value. Needs ``client_secret``.
            client_secret: Public API client secret; overrides the settings
                value. Needs ``client_id``.
            mailto: Contact address for the ``User-Agent``; overrides the
                settings value.
            base_url: API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
        """
        resolved = settings or get_settings()
        overrides: dict[str, str | SecretStr] = {}
        if access_token is not None:
            overrides["access_token"] = SecretStr(access_token)
        if client_id is not None:
            overrides["client_id"] = client_id
        if client_secret is not None:
            overrides["client_secret"] = SecretStr(client_secret)
        if mailto is not None:
            overrides["mailto"] = mailto
        if overrides:
            resolved = resolved.model_copy(update=overrides)
        super().__init__(
            base_url=base_url or ORCID_API_BASE_URL,
            settings=resolved,
            unwrapper=OrcidUnwrapper(),
            auth=_resolve_auth(resolved),
            http_client=http_client,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @cached_property
    def record(self) -> RecordClient:
        """The record summary resource."""
        return RecordClient(self)

    @cached_property
    def person(self) -> PersonClient:
        """The person section and its sub-sections."""
        return PersonClient(self)

    @cached_property
    def activities(self) -> ActivitiesClient:
        """The activities summary, its sections, and single items."""
        return ActivitiesClient(self)

    @cached_property
    def expanded_search(self) -> ExpandedSearchClient:
        """The expanded search route with profile fields per result."""
        return ExpandedSearchClient(self)

    @cached_property
    def search(self) -> SolrSearchClient:
        """The Solr-compatible search route."""
        return SolrSearchClient(self)


__all__ = ["OrcidClient"]
