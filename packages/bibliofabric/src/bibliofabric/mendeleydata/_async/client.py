"""Async Mendeley Data client; the single source of truth for the sync twin."""

import logging
from functools import cached_property
from http import HTTPStatus
from typing import override

import httpx

from bibliofabric import BaseApiClient
from bibliofabric._async.oai import OaiPmhResource
from bibliofabric.auth import NoAuth
from bibliofabric.cache import ResponseCache
from bibliofabric.config import resolve_settings

from ..config import MendeleyDataSettings
from ..dialect import MENDELEY_DATA_API_BASE_URL
from ..unwrapper import MendeleyDataUnwrapper, envelope_error
from .resources.customers import CustomersResource
from .resources.datasets import DatasetsResource
from .resources.metrics import MetricsResource

logger = logging.getLogger(__name__)

#: Path of the OAI-PMH repository on the host of the base URL.
OAI_PATH = "/oai"


class MendeleyDataClient(BaseApiClient):
    """Client for the Mendeley Data public API.

    The API is anonymous and publishes no rate limit; the client paces
    itself to two requests per second by default. It reports every error in
    the body of an HTTP 200 answer, so the client reads each JSON response
    and raises the error the body names (404 as ``NotFoundError``, 400 as
    ``ConfigurationError``) before any caller sees the body. The client
    sends ``Accept: application/json`` on every route except OAI-PMH.
    ``mailto`` sets the contact address in the ``User-Agent``; an explicit
    argument wins over the settings value.
    """

    def __init__(
        self,
        settings: MendeleyDataSettings | None = None,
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
            base_url: API base URL override (testing). The OAI-PMH
                endpoint moves with it, to the ``/oai`` path of its host.
            http_client: Optional pre-configured ``httpx.AsyncClient`` (caller
                retains ownership and is responsible for closing it).
            cache: Optional ``ResponseCache``; a passed cache stays caller-owned
                (the client closes only caches it built itself).
        """
        resolved = resolve_settings(settings, MendeleyDataSettings, mailto=mailto)
        super().__init__(
            base_url=base_url or MENDELEY_DATA_API_BASE_URL,
            settings=resolved,
            unwrapper=MendeleyDataUnwrapper(),
            auth=NoAuth(),
            http_client=http_client,
            cache=cache,
        )
        logger.debug("%s initialized.", type(self).__name__)

    @property
    def _default_headers(self) -> dict[str, str]:
        """Headers sent with every request: the JSON representation."""
        return {"Accept": "application/json"}

    @override
    def _on_response(self, response: httpx.Response) -> None:
        """Raise the error that an HTTP 200 error body of Mendeley Data names.

        The API keeps the transport status at 200 and writes the real status
        into the body: ``{"error": 404}`` for an unknown dataset, version or
        file, ``{"error": 400}`` for a rejected request, and
        ``{"error": {"message": "...", "status": 404}}`` for a dataset that
        does not exist. Reading every JSON answer here covers every route
        and every caller, including ``request()``. A body that is not JSON
        (an OAI-PMH document, a ``HEAD`` answer) or a response whose stream
        is not consumed yet is left alone.
        """
        if response.status_code != HTTPStatus.OK or not response.is_stream_consumed:
            return
        try:
            body = response.json()
        except ValueError:
            return
        error = envelope_error(
            body,
            response=response,
            redacted_query_params=self._redacted_query_params,
        )
        if error is not None:
            raise error

    @cached_property
    def datasets(self) -> DatasetsResource:
        """The datasets resource: records, versions, snapshots, files, folders."""
        return DatasetsResource(self)

    @cached_property
    def metrics(self) -> MetricsResource:
        """The usage counts of one dataset, over every version."""
        return MetricsResource(self)

    @cached_property
    def customers(self) -> CustomersResource:
        """The tenant that owns a dataset (``customer_id`` of a record)."""
        return CustomersResource(self)

    @cached_property
    def oai(self) -> OaiPmhResource:
        """The OAI-PMH harvester for ``https://data.mendeley.com/oai``.

        The repository is the public list route: ``iterate_records`` walks
        every published dataset and ``iterate_identifiers`` every id. It
        offers the ``oai_dc``, ``datacite``, and ``oai_datacite`` prefixes
        and answers its own errors in an XML document with HTTP 200.
        """
        endpoint = str(httpx.URL(self.base_url).copy_with(path=OAI_PATH))
        return OaiPmhResource(self, endpoint=endpoint, error_status=None)


__all__ = ["MendeleyDataClient"]
