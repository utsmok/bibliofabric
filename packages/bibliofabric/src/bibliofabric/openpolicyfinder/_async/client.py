"""Async Jisc Open Policy Finder client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx
from pydantic import SecretStr

from bibliofabric import BaseApiClient
from bibliofabric.auth import HeaderAuth, NoAuth
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import OpenPolicyFinderSettings
from ..dialect import OPENPOLICYFINDER_API_BASE_URL
from ..unwrapper import OpenPolicyFinderUnwrapper
from .object_ids import ObjectIdsResource
from .resources import (
    FunderGroupsResource,
    FundersResource,
    JournalsResource,
    PoliciesResource,
    PublishersResource,
    RepositoriesResource,
)

logger = logging.getLogger(__name__)


class OpenPolicyFinderClient(BaseApiClient):
    """Client for the Jisc Open Policy Finder API.

    Every route needs an API key, sent as the ``x-api-key`` header. Pass
    ``api_key=`` or set ``OPENPOLICYFINDER_API_KEY`` (environment or
    ``.env``); without a key the client still constructs, and the first
    request fails with :class:`bibliofabric.AuthError`. The key stays out of
    logs and error strings through the auth strategy redaction.

    The data is licensed CC BY-NC-ND 4.0, so the API is for non-commercial
    use; see the Jisc developer pages.
    """

    def __init__(
        self,
        settings: OpenPolicyFinderSettings | None = None,
        *,
        api_key: str | None = None,
        mailto: str | None = None,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            api_key: API key; overrides the settings value. Pass ``""`` to
                force anonymous access even when the settings carry a key.
            mailto: Contact address; overrides the settings value and lands
                in the ``User-Agent``.
            base_url: API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(settings, OpenPolicyFinderSettings, mailto=mailto)
        raw_key = resolved.api_key if api_key is None else api_key
        key = (
            raw_key.get_secret_value()
            if isinstance(raw_key, SecretStr)
            else (raw_key or "")
        ).strip() or None
        super().__init__(
            base_url=base_url or OPENPOLICYFINDER_API_BASE_URL,
            settings=resolved,
            unwrapper=OpenPolicyFinderUnwrapper(),
            auth=HeaderAuth("x-api-key", key) if key else NoAuth(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @cached_property
    def funders(self) -> FundersResource:
        """The funder records resource client."""
        return FundersResource(self)

    @cached_property
    def funder_groups(self) -> FunderGroupsResource:
        """The funder group records resource client."""
        return FunderGroupsResource(self)

    @cached_property
    def publishers(self) -> PublishersResource:
        """The publisher records resource client."""
        return PublishersResource(self)

    @cached_property
    def policies(self) -> PoliciesResource:
        """The publisher policy records resource client."""
        return PoliciesResource(self)

    @cached_property
    def journals(self) -> JournalsResource:
        """The journal records resource client (``item-type=publication``)."""
        return JournalsResource(self)

    @cached_property
    def repositories(self) -> RepositoriesResource:
        """The repository records resource client (the OpenDOAR directory)."""
        return RepositoriesResource(self)

    @cached_property
    def object_ids(self) -> ObjectIdsResource:
        """The CSV id directory resource client."""
        return ObjectIdsResource(self)


__all__ = ["OpenPolicyFinderClient"]
