"""Async Gateway to Research client; the single source of truth for the sync twin."""

import logging
from functools import cached_property
from http import HTTPStatus

import httpx

from bibliofabric import BaseApiClient
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings
from bibliofabric.exceptions import (
    APIError,
    BibliofabricError,
    RetiredApiError,
    attached_request,
)

from ..config import UkriGtrSettings
from ..unwrapper import GtrUnwrapper
from .configs import ConfigsResource
from .funds import FundsResource
from .organisations import OrganisationsResource
from .outcomes import OutcomesResource
from .persons import PersonsResource
from .projects import ProjectsResource
from .resources import UKRIGTR_API_BASE_URL
from .v3 import UKRIGTR_V3_API_PATH, GtrV3

logger = logging.getLogger(__name__)

_RETIRED_GTR2_MESSAGE = (
    "The Gateway to Research API (GTR-2) was retired in December 2026 and "
    "every request to it answers 410 Gone; use client.v3 (the GTR-3 API, "
    "https://gtr.ukri.org/api/v3) instead."
)


class UkriGtrClient(BaseApiClient):
    """Client for the UKRI Gateway to Research APIs.

    The wrapped GTR-2 API needs no credentials. The client sends
    ``Accept: application/vnd.rcuk.gtr.json-v7`` on every GTR-2 request;
    without a versioned Accept header the API answers XML. The ``v3``
    attribute holds the newer GTR-3 service, which rejects that header and
    gets its own ``Accept: application/json`` on every request.
    """

    def __init__(
        self,
        settings: UkriGtrSettings | None = None,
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
        resolved = resolve_settings(settings, UkriGtrSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or UKRIGTR_API_BASE_URL,
            settings=resolved,
            unwrapper=GtrUnwrapper(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: JSON GTR-2 schema version 7."""
        return {"Accept": "application/vnd.rcuk.gtr.json-v7"}

    def _map_error(self, error: BibliofabricError) -> BibliofabricError:
        """Map a 410 from a GTR-2 route to a retired-API error.

        The GTR-2 API answers 410 on every route since its December 2026
        retirement; without this hook it would surface as a generic
        ``APIError``. A v3 request keeps the status it answered.
        """
        request = attached_request(error.response) or error.request
        if (
            isinstance(error, APIError)
            and error.status_code == HTTPStatus.GONE
            and request is not None
            and not request.url.path.startswith(UKRIGTR_V3_API_PATH)
        ):
            return RetiredApiError(
                _RETIRED_GTR2_MESSAGE,
                body=error.body,
                response=error.response,
                redacted_query_params=self._redacted_query_params,
            )
        return error

    @cached_property
    def projects(self) -> ProjectsResource:
        """The project resource: ``/projects`` queries and sub-routes."""
        return ProjectsResource(self)

    @cached_property
    def persons(self) -> PersonsResource:
        """The person resource: ``/persons`` queries and sub-routes."""
        return PersonsResource(self)

    @cached_property
    def organisations(self) -> OrganisationsResource:
        """The organisation resource: ``/organisations`` queries and sub-routes."""
        return OrganisationsResource(self)

    @cached_property
    def funds(self) -> FundsResource:
        """The fund resource: ``/funds`` queries and ``/funds/{id}``."""
        return FundsResource(self)

    @cached_property
    def outcomes(self) -> OutcomesResource:
        """The outcome resource: the merged ``/outcomes`` route and the types."""
        return OutcomesResource(self)

    @cached_property
    def configs(self) -> ConfigsResource:
        """The metadata resource: ``/configs/{resource}`` and ``/examples``."""
        return ConfigsResource(self)

    @cached_property
    def v3(self) -> GtrV3:
        """The GTR-3 API namespace: ``awards``, ``persons``, ``organisations``,
        ``outcomes``, and ``metadata()``, against ``https://gtr.ukri.org/api/v3``."""
        return GtrV3(self)


__all__ = ["UkriGtrClient"]
