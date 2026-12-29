"""Async OSF Preprints API client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx
from pydantic import SecretStr

from bibliofabric import BaseApiClient
from bibliofabric.auth import NoAuth, StaticTokenAuth
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import OsfPreprintsSettings
from ..dialect import OSFPREPRINTS_API_BASE_URL
from ..unwrapper import OsfUnwrapper
from .preprints import PreprintsResource
from .projects import ProjectsResource
from .providers import ProvidersResource

logger = logging.getLogger(__name__)


class OsfPreprintsClient(BaseApiClient):
    """Client for the OSF Preprints API (JSON:API, base ``/v2/``).

    Public reads need no credentials. Pass ``api_key`` (an OSF personal
    token) to read private preprints and provider moderation data; the
    token goes out as ``Authorization: Bearer``.
    """

    def __init__(
        self,
        settings: OsfPreprintsSettings | None = None,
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
            api_key: OSF personal token; overrides the settings value.
                Pass ``""`` to force anonymous access even when the settings
                carry a token.
            mailto: Contact address for the ``User-Agent``; overrides the
                ``mailto`` value of ``settings``.
            base_url: API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(settings, OsfPreprintsSettings, mailto=mailto)
        raw_key = resolved.api_key if api_key is None else api_key
        token = (
            raw_key.get_secret_value()
            if isinstance(raw_key, SecretStr)
            else (raw_key or "")
        ).strip() or None
        super().__init__(
            base_url=base_url or OSFPREPRINTS_API_BASE_URL,
            settings=resolved,
            unwrapper=OsfUnwrapper(),
            auth=StaticTokenAuth(token) if token else NoAuth(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON:API representation."""
        return {"Accept": "application/vnd.api+json"}

    @cached_property
    def preprints(self) -> PreprintsResource:
        """The preprints resource client."""
        return PreprintsResource(self)

    @cached_property
    def projects(self) -> ProjectsResource:
        """The project (API ``nodes``) resource client."""
        return ProjectsResource(self)

    @cached_property
    def providers(self) -> ProvidersResource:
        """The preprint provider resource client."""
        return ProvidersResource(self)


__all__ = ["OsfPreprintsClient"]
