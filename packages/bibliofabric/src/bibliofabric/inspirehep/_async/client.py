"""The INSPIRE-HEP API clients.

``InspireHepClient`` owns settings resolution and the default headers.
``scripts/unasync.py`` generates the sync twin ``InspireHepSyncClient`` from
this module.
"""

import logging
from functools import cached_property

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import InspireHepSettings
from ..dialect import INSPIREHEP_API_BASE_URL
from ..unwrapper import InspireHepUnwrapper
from .authors import AuthorsResource
from .collections import (
    ConferencesResource,
    DataResource,
    ExperimentsResource,
    InstitutionsResource,
    JobsResource,
    JournalsResource,
    SeminarsResource,
)
from .literature import LiteratureResource

logger = logging.getLogger(__name__)


class InspireHepClient(BaseApiClient):
    """Client for the INSPIRE-HEP API.

    The API needs no credentials and answers JSON. ``mailto`` sets the
    contact address in the ``User-Agent``; an explicit argument wins over
    the settings value.
    """

    def __init__(
        self,
        settings: InspireHepSettings | None = None,
        *,
        mailto: str | None = None,
        base_url: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: ResponseCache | None = None,
    ) -> None:
        """Build the client.

        Args:
            settings: Settings instance; ``None`` loads from the environment.
            mailto: Contact address; overrides the settings value and lands
                in the ``User-Agent``.
            base_url: API base URL override (testing).
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(settings, InspireHepSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or INSPIREHEP_API_BASE_URL,
            settings=resolved,
            unwrapper=InspireHepUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @cached_property
    def literature(self) -> LiteratureResource:
        """The literature collection."""
        return LiteratureResource(self)

    @cached_property
    def authors(self) -> AuthorsResource:
        """The authors collection."""
        return AuthorsResource(self)

    @cached_property
    def institutions(self) -> InstitutionsResource:
        """The institutions collection."""
        return InstitutionsResource(self)

    @cached_property
    def journals(self) -> JournalsResource:
        """The journals collection."""
        return JournalsResource(self)

    @cached_property
    def jobs(self) -> JobsResource:
        """The jobs collection."""
        return JobsResource(self)

    @cached_property
    def seminars(self) -> SeminarsResource:
        """The seminars collection."""
        return SeminarsResource(self)

    @cached_property
    def conferences(self) -> ConferencesResource:
        """The conferences collection."""
        return ConferencesResource(self)

    @cached_property
    def experiments(self) -> ExperimentsResource:
        """The experiments collection."""
        return ExperimentsResource(self)

    @cached_property
    def data(self) -> DataResource:
        """The data collection."""
        return DataResource(self)


__all__ = ["InspireHepClient"]
