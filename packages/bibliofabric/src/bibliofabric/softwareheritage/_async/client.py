"""Async Software Heritage client; the single source of truth for the sync twin."""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient, NullUnwrapper
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import SoftwareHeritageSettings
from ..dialect import SWH_API_BASE_URL, SWH_PING_PATH
from .contents import ContentsResource
from .directories import DirectoriesResource
from .extid import ExtidResource
from .forges import ForgeRequestsResource
from .known import KnownResource
from .metadata import MetadataResource
from .origins import OriginsResource
from .provenance import ProvenanceResource
from .releases import ReleasesResource
from .resolve import RawResource, ResolveResource
from .revisions import RevisionsResource
from .saves import SavesResource
from .snapshots import SnapshotsResource
from .stats import StatsResource
from .vault import VaultResource

logger = logging.getLogger(__name__)


class SoftwareHeritageClient(BaseApiClient):
    """Client for the Software Heritage archive Web API.

    The API needs no credentials. The client paces itself to one request
    every 30 seconds by default, the budget the anonymous limit of 120
    requests per hour admits, and sends ``Accept: application/json`` on every
    request.
    """

    def __init__(
        self,
        settings: SoftwareHeritageSettings | None = None,
        *,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            base_url: API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(settings, SoftwareHeritageSettings)
        super().__init__(
            base_url=base_url or SWH_API_BASE_URL,
            settings=resolved,
            unwrapper=NullUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @cached_property
    def origins(self) -> OriginsResource:
        """The origin, origins, and origin visit routes."""
        return OriginsResource(self)

    @cached_property
    def snapshots(self) -> SnapshotsResource:
        """The snapshot route with its branch pages."""
        return SnapshotsResource(self)

    @cached_property
    def revisions(self) -> RevisionsResource:
        """The revision routes: revisions, their log, and root directory."""
        return RevisionsResource(self)

    @cached_property
    def releases(self) -> ReleasesResource:
        """The release route."""
        return ReleasesResource(self)

    @cached_property
    def directories(self) -> DirectoriesResource:
        """The directory routes: entry lists and path lookups."""
        return DirectoriesResource(self)

    @cached_property
    def contents(self) -> ContentsResource:
        """The content routes: blob metadata, derived facts, and raw bytes."""
        return ContentsResource(self)

    @cached_property
    def known(self) -> KnownResource:
        """The ``/known/`` existence check for SWHIDs."""
        return KnownResource(self)

    @cached_property
    def resolve(self) -> ResolveResource:
        """The ``/resolve/`` route for SWHIDs."""
        return ResolveResource(self)

    @cached_property
    def raw(self) -> RawResource:
        """The ``/raw/`` route: the internal bytes of an archive object."""
        return RawResource(self)

    @cached_property
    def extid(self) -> ExtidResource:
        """The external identifier routes."""
        return ExtidResource(self)

    @cached_property
    def provenance(self) -> ProvenanceResource:
        """The provenance routes."""
        return ProvenanceResource(self)

    @cached_property
    def metadata(self) -> MetadataResource:
        """The intrinsic, extrinsic, raw, and citation metadata routes."""
        return MetadataResource(self)

    @cached_property
    def vault(self) -> VaultResource:
        """The vault routes: cooking status and cooked bundle downloads."""
        return VaultResource(self)

    @cached_property
    def saves(self) -> SavesResource:
        """The save request routes."""
        return SavesResource(self)

    @cached_property
    def forges(self) -> ForgeRequestsResource:
        """The add-forge request routes."""
        return ForgeRequestsResource(self)

    @cached_property
    def stats(self) -> StatsResource:
        """The archive statistics route."""
        return StatsResource(self)

    async def ping(self) -> bool:
        """Return ``True`` when the API answers its health check with ``pong``."""
        response = await self.request("GET", SWH_PING_PATH)
        try:
            payload = response.json()
        except ValueError:
            return response.text.strip() == "pong"
        return payload == "pong"


__all__ = ["SoftwareHeritageClient"]
