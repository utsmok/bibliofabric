"""Clients for the GTR-3 API (`https://gtr.ukri.org/api/v3`).

GTR-3 is a separate service from the wrapped GTR-2 API, mounted on the same
client under ``client.v3``. The routes need no credentials, page with
``page`` and ``size`` (20 to 100), and read facet filters as repeated query
parameters. The API rejects the GTR-2 ``Accept`` header with HTTP 406, so
every request here overrides it with ``Accept: application/json``.
"""

import logging
from collections.abc import Mapping, Sequence
from functools import cached_property
from http import HTTPStatus
from typing import Any, ClassVar
from urllib.parse import quote

import httpx
from pydantic import BaseModel

from bibliofabric import APIError, BaseApiClient, NotFoundError, Resource
from bibliofabric.exceptions import (
    ConfigurationError,
    attached_request,
    validate_model,
)
from bibliofabric.paging import QueryDialect

from ..models.v3 import (
    V3Award,
    V3AwardOutcomes,
    V3Metadata,
    V3MetadataResponse,
    V3Organisation,
    V3Outcome,
    V3Person,
)
from ..v3unwrapper import GtrV3Unwrapper

logger = logging.getLogger(__name__)

#: Path of the GTR-3 API on the same origin as the wrapped GTR-2 API.
UKRIGTR_V3_API_PATH = "/api/v3"

#: Headers for every v3 request. The GTR-2 ``Accept`` header the client sends
#: by default makes v3 answer 406, and the API types its responses by it.
V3_HEADERS: dict[str, str] = {"Accept": "application/json"}

#: The v3 query dialect: 1-based ``page`` numbers, ``size`` between 20 and 100
#: (the upstream default is 20; ``iterate()`` uses 100), ``query`` for free
#: text, and a two-part sort split into ``sortfield`` and ``sortorder``.
UKRIGTR_V3_DIALECT = QueryDialect(
    page_size_param="size",
    min_page_size=20,
    max_page_size=100,
    default_page_size=20,
    iterate_page_size=100,
    count_page_size=20,
    page_param="page",
    page_start=1,
    offset_param=None,
    cursor_param=None,
    sort_param="sortfield",
    query_param="query",
    select_param=None,
)

_SORT_DIRECTIONS = {"asc": "A", "a": "A", "desc": "D", "d": "D"}
_MAX_SORT_PARTS = 2


def _v3_origin(client: BaseApiClient) -> str:
    """Absolute origin of the client base URL.

    The v3 service lives on the origin of the client base URL but outside
    its ``/gtr/api`` prefix, so a v3 path cannot ride the client base; the
    absolute URL makes the request independent of the HTTP client's own
    base URL.
    """
    return str(httpx.URL(client.base_url).copy_with(path="/")).rstrip("/")


def _v3_url(client: BaseApiClient, path: str) -> str:
    """Absolute URL of an origin-relative v3 path."""
    return f"{_v3_origin(client)}{path}"


class GtrV3Resource[E: BaseModel](Resource[E]):
    """Base resource for GTR-3 routes.

    Sends ``Accept: application/json`` on every request (the shared client's
    GTR-2 header would be rejected), splits ``sort`` into ``sortfield`` and
    ``sortorder`` (``A`` or ``D``), serializes list criteria as repeated
    parameters, and unwraps v3 envelopes. ``batch_get`` is disabled: the API
    has no query that returns many records by id. The ``idtype`` argument of
    ``get()`` selects the id vocabulary of the path parameter; each resource
    declares the values it accepts.
    """

    #: The API has no by-id batch query; ``person`` and ``organisation`` take
    #: one id each and would be the wrong semantics for a batch.
    batch_size = 0

    dialect = UKRIGTR_V3_DIALECT

    #: Id vocabularies the route accepts for the path id.
    _ID_TYPES: ClassVar[tuple[str, ...]] = ("id",)

    _v3_unwrapper = GtrV3Unwrapper()

    @property
    def _unwrapper(self) -> GtrV3Unwrapper:
        """Return the v3 envelope unwrapper instead of the client's GTR-2 one."""
        return self._v3_unwrapper

    async def _search_request(
        self,
        query: str | None,
        query_params: Mapping[str, Any],
        *,
        cursor: str | None = None,
    ) -> Any:
        """Send one list request with the v3 Accept header."""
        if cursor is not None:
            raise ConfigurationError(
                f"{type(self).__name__} does not support cursor paging "
                "(dialect.cursor_param is None)."
            )
        return await self._client.request(
            "GET",
            _v3_url(self._client, self._search_path(query)),
            params=query_params,
            headers=V3_HEADERS,
        )

    def _build_filter_params(
        self, filters: BaseModel | Mapping[str, Any] | None
    ) -> dict[str, Any]:
        """Serialize filters as repeated query parameters.

        The API ORs repeated values within one facet; a comma-joined value
        would read as one literal value.
        """
        if filters is None:
            return {}
        if isinstance(filters, BaseModel):
            dumped = filters.model_dump(exclude_none=True, by_alias=True)
        else:
            dumped = {key: value for key, value in filters.items() if value is not None}
        params: dict[str, Any] = {}
        for key, value in dumped.items():
            if isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
                values = list(value)
                if values:
                    params[str(key)] = values
            else:
                params[str(key)] = value
        return params

    def _format_sort(self, sort: str | Sequence[str]) -> dict[str, str]:
        """Convert a sort request into the ``sortfield`` and ``sortorder`` parameters."""
        text = sort if isinstance(sort, str) else " ".join(sort)
        parts = text.split()
        if not parts or len(parts) > _MAX_SORT_PARTS:
            raise ConfigurationError(
                f"{type(self).__name__} takes sort as '<sort field> [asc|desc]', "
                f"got {sort!r}."
            )
        params = {"sortfield": parts[0]}
        if len(parts) == _MAX_SORT_PARTS:
            direction = _SORT_DIRECTIONS.get(parts[1].lower())
            if direction is None:
                raise ConfigurationError(
                    f"{type(self).__name__} accepts the sort directions "
                    f"'asc' and 'desc', got {parts[1]!r}."
                )
            params["sortorder"] = direction
        return params

    async def get(
        self,
        id: str | int,
        *,
        idtype: str | None = None,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> E:
        """Fetch one entity by id; 404 raises :class:`NotFoundError`.

        ``idtype`` selects the vocabulary of the path id; the accepted values
        differ per resource and a foreign value raises
        :class:`ConfigurationError`.
        """
        query_params: dict[str, Any] = {}
        if idtype is not None:
            if idtype not in self._ID_TYPES:
                raise ConfigurationError(
                    f"{type(self).__name__} accepts the id types "
                    f"{', '.join(self._ID_TYPES)}, got {idtype!r}."
                )
            query_params["idtype"] = idtype
        if select is not None:
            if self.dialect.select_param is None:
                raise ConfigurationError(
                    f"{type(self).__name__} does not support field selection "
                    "(dialect.select_param is None)."
                )
            if select:
                query_params[self.dialect.select_param] = ",".join(select)
        if params is not None:
            query_params.update(params)
        response = await self._client.request(
            "GET",
            _v3_url(self._client, self._item_path(id)),
            params=query_params or None,
            headers=V3_HEADERS,
        )
        body = self._client._parse_body(response)
        with self._unwrap_context(response):
            data = self._unwrapper.item(body)
        return self._validate(
            data, request=attached_request(response), response=response
        )

    async def exists(self, id: str | int) -> bool:
        """Return ``True`` when ``id`` exists (HTTP HEAD); 404 returns ``False``.

        APIs without a HEAD route answer 405 or 501; the probe then falls
        back to one ``GET`` of the same path and reads its status.
        """
        try:
            await self._client.request(
                "HEAD", _v3_url(self._client, self._item_path(id)), headers=V3_HEADERS
            )
        except NotFoundError:
            return False
        except APIError as error:
            if error.status_code not in (HTTPStatus.METHOD_NOT_ALLOWED, 501):
                raise
            logger.debug(
                "%s has no HEAD route (status %s); falling back to GET for exists().",
                type(self).__name__,
                error.status_code,
            )
            try:
                await self._client.request(
                    "GET",
                    _v3_url(self._client, self._item_path(id)),
                    headers=V3_HEADERS,
                )
            except NotFoundError:
                return False
        return True


class V3AwardsResource(GtrV3Resource[V3Award]):
    """Client for GTR-3 award search: ``/api/v3/awards`` and ``/api/v3/awards/{id}``.

    Sort fields: ``score``, ``startDate``, ``endDate``, ``totalGrantValue``.
    Searches that filter by ``person`` or ``organisation`` add an
    ``entity_link`` to every list record with the role of the linked entity.
    """

    path = f"{UKRIGTR_V3_API_PATH}/awards"
    model = V3Award
    _ID_TYPES = ("id", "grantRef")

    async def outcomes(
        self,
        id: str,
        *,
        idtype: str | None = None,
        outcome_type: Sequence[str] | None = None,
    ) -> V3AwardOutcomes:
        """Fetch the outcomes of one award (``/awards/{id}/outcomes``).

        ``outcome_type`` repeats the ``outcometype`` parameter to restrict
        the response to one or more outcome types.
        """
        query_params: dict[str, Any] = {}
        if idtype is not None:
            if idtype not in self._ID_TYPES:
                raise ConfigurationError(
                    f"{type(self).__name__} accepts the id types "
                    f"{', '.join(self._ID_TYPES)}, got {idtype!r}."
                )
            query_params["idtype"] = idtype
        if outcome_type is not None:
            query_params["outcometype"] = list(outcome_type)
        response = await self._client.request(
            "GET",
            _v3_url(
                self._client,
                f"{self.path.rstrip('/')}/{quote(str(id), safe='')}/outcomes",
            ),
            params=query_params or None,
            headers=V3_HEADERS,
        )
        body = self._client._parse_body(response)
        return validate_model(
            V3AwardOutcomes,
            body,
            request=attached_request(response),
            response=response,
        )


class V3PersonsResource(GtrV3Resource[V3Person]):
    """Client for GTR-3 person search: ``/api/v3/persons`` and ``/api/v3/persons/{id}``.

    Sort fields: ``score``, ``firstName``, ``surname``. The API has no
    per-person sub-routes; the awards of a person come from
    ``client.v3.awards.search(filters=V3AwardFilters(person=id))``.
    """

    path = f"{UKRIGTR_V3_API_PATH}/persons"
    model = V3Person


class V3OrganisationsResource(GtrV3Resource[V3Organisation]):
    """Client for GTR-3 organisation search: ``/api/v3/organisations`` and
    ``/api/v3/organisations/{id}``.

    Sort fields: ``score``, ``name``. ``get()`` also accepts the external id
    vocabularies ``chRegNumber``, ``charityNumber``, and ``ukprn``. The
    ``filters`` argument of ``search()`` takes :class:`V3OrganisationFilters`.
    """

    path = f"{UKRIGTR_V3_API_PATH}/organisations"
    model = V3Organisation
    _ID_TYPES = ("id", "chRegNumber", "charityNumber", "ukprn")


class V3OutcomesResource(GtrV3Resource[V3Outcome]):
    """Client for GTR-3 outcome search: ``/api/v3/outcomes`` and ``/api/v3/outcomes/{id}``.

    Sort fields: ``score``, ``pubDate``, ``authorName``, and ``title`` for
    publications; ``title`` and ``outcomeType`` for other outcome types.
    ``get()`` merges the detail envelope, so the record carries the award of
    the outcome, its common detail fields, and the type-specific block. The
    ``filters`` argument of ``search()`` takes :class:`V3OutcomeFilters`.
    """

    path = f"{UKRIGTR_V3_API_PATH}/outcomes"
    model = V3Outcome


class GtrV3:
    """The GTR-3 API namespace of :class:`UkriGtrClient`; the entry point is
    ``client.v3``.

    Attributes:
        awards: award search, records by id (``grantRef`` included), and the
            per-award outcomes route.
        persons: person search and records by id.
        organisations: organisation search and records by id (Companies
            House, charity, and UKPRN ids included).
        outcomes: outcome search and detail records by id.

    ``metadata()`` returns the dataset metadata of ``/gtrmetadata``. The
    awards of a person or organisation come from the ``person`` and
    ``organisation`` filters of ``awards.search()``.
    """

    def __init__(self, client: BaseApiClient) -> None:
        """Bind the namespace to a client; built by ``UkriGtrClient.v3``."""
        self._client = client

    @cached_property
    def awards(self) -> V3AwardsResource:
        """The award resource: ``/api/v3/awards`` queries and sub-routes."""
        return V3AwardsResource(self._client)

    @cached_property
    def persons(self) -> V3PersonsResource:
        """The person resource: ``/api/v3/persons`` queries and records."""
        return V3PersonsResource(self._client)

    @cached_property
    def organisations(self) -> V3OrganisationsResource:
        """The organisation resource: ``/api/v3/organisations`` queries and records."""
        return V3OrganisationsResource(self._client)

    @cached_property
    def outcomes(self) -> V3OutcomesResource:
        """The outcome resource: ``/api/v3/outcomes`` queries and records."""
        return V3OutcomesResource(self._client)

    async def metadata(self) -> V3Metadata:
        """Return the dataset metadata of ``/api/v3/gtrmetadata``.

        The items carry the name, label, group, type, updated date, and typed
        value of every metadata field UKRI publishes about the dataset.
        """
        response = await self._client._fetch_model(
            V3MetadataResponse,
            _v3_url(self._client, f"{UKRIGTR_V3_API_PATH}/gtrmetadata"),
            headers=V3_HEADERS,
        )
        return response.metadata or V3Metadata()


__all__ = [
    "GtrV3",
    "GtrV3Resource",
    "UKRIGTR_V3_API_PATH",
    "UKRIGTR_V3_DIALECT",
    "V3AwardsResource",
    "V3OrganisationsResource",
    "V3OutcomesResource",
    "V3PersonsResource",
]
