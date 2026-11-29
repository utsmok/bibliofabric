"""Resource clients for the OpenAIRE Graph and Scholexplorer APIs."""

import logging
import re
from collections.abc import AsyncIterator, Callable, Mapping, Sequence
from typing import Any, ClassVar
from urllib.parse import quote

from pydantic import BaseModel

from bibliofabric import (
    BaseApiClient,
    OnError,
    ResourceClient,
    unsupported_operation,
    validate_model,
)
from bibliofabric._async._concurrency import run_bounded
from bibliofabric.exceptions import ConfigurationError, NotFoundError, ValidationError
from bibliofabric.ids import is_doi, normalize_doi, normalize_orcid
from bibliofabric.paging import Page, QueryDialect

from ..dialect import (
    GRAPH_DIALECT,
    LINKS_DIALECT,
    MAX_OR_VALUES,
    SCHOLIX_DIALECT,
)
from ..filters import (
    DataSourcesFilters,
    GraphFilters,
    LinksFilters,
    OrganizationsFilters,
    PersonsFilters,
    ProjectsFilters,
    ResearchProductsFilters,
    ScholixFilters,
    encode_filter_mapping,
)
from ..models import (
    DataSource,
    Organization,
    Person,
    Project,
    Relation,
    RelationInfo,
    ResearchProduct,
    ScholixLinkProvider,
    ScholixPublisher,
    ScholixRelationship,
)

logger = logging.getLogger(__name__)

_ORCID_PATTERN = re.compile(r"\d{4}-\d{4}-\d{4}-\d{3}[\dX]")


def _orcid_shaped(value: str) -> bool:
    """Whether ``value`` looks like an ORCID iD in any usual spelling."""
    return bool(_ORCID_PATTERN.fullmatch(normalize_orcid(value)))


class GraphResource[E: BaseModel](ResourceClient[E]):
    """Base for the five V4 entity endpoints.

    Sends all filter criteria as one V4 ``filter`` expression, validates sort
    fields per entity, serves single-entity ``get()`` through the V3 by-id
    route (V4 has none), enforces offset and OR-list limits client-side, and
    exposes typed ``facets``/``group_by`` helpers.
    """

    dialect: ClassVar[QueryDialect] = GRAPH_DIALECT
    sort_fields: ClassVar[frozenset[str]] = frozenset({"relevance"})

    def build_filter_params(
        self, filters: BaseModel | Mapping[str, Any] | None
    ) -> dict[str, str]:
        """Convert filter criteria into the single V4 ``filter`` parameter.

        A ``GraphFilters`` model or a plain mapping both become ``field:value``
        entries joined with commas; list values become pipe-separated ORs.
        Empty filter models and empty list entries are omitted.
        """
        if filters is None:
            return {}
        if isinstance(filters, Mapping):
            expression = encode_filter_mapping(filters)
            return {"filter": expression} if expression else {}
        if isinstance(filters, GraphFilters):
            expression = filters.to_expression()
            return {"filter": expression} if expression else {}
        dumped = filters.model_dump(exclude_none=True, by_alias=True)
        expression = encode_filter_mapping(dumped)
        return {"filter": expression} if expression else {}

    def format_sort(self, sort: str | Sequence[str]) -> dict[str, str]:
        """Validate sort fields against the entity's allowed fields.

        Accepts ``"citation_count:desc"`` or a list of such entries; the
        direction is optional and defaults to the API default.
        """
        if self.dialect.sort_param is None:
            return {}
        entries = [sort] if isinstance(sort, str) else list(sort)
        normalized: list[str] = []
        for entry in entries:
            for raw in entry.split(","):
                piece = raw.strip()
                if not piece:
                    continue
                raw_field, has_dir, raw_direction = piece.partition(":")
                field = raw_field.strip()
                if field not in self.sort_fields:
                    valid = ", ".join(sorted(self.sort_fields))
                    raise ConfigurationError(
                        f"Invalid sort field {field!r} for {type(self).__name__}. "
                        f"Valid fields: {valid}."
                    )
                if has_dir:
                    direction = raw_direction.strip().lower()
                    if direction not in ("asc", "desc"):
                        raise ConfigurationError(
                            f"Invalid sort direction {raw_direction!r}; use asc or desc."
                        )
                    normalized.append(f"{field}:{direction}")
                else:
                    normalized.append(field)
        if not normalized:
            return {}
        return {self.dialect.sort_param: ",".join(normalized)}

    def build_batch_params(self, field: str, values: Sequence[str]) -> dict[str, Any]:
        """Encode one batch chunk as a V4 OR expression: ``field:a|b|c``."""
        if len(values) > MAX_OR_VALUES:
            raise ConfigurationError(
                f"Batch chunk for {field!r} has {len(values)} values; "
                f"OpenAIRE V4 accepts at most {MAX_OR_VALUES} OR values per field."
            )
        return {"filter": f"{field}:{'|'.join(values)}"}

    def item_path(self, id: str | int) -> str:
        """Return the V3 by-id path for ``id``; V4 has no by-id route.

        Colons stay unencoded: the V3 by-id routes expect the raw
        ``prefix::suffix`` identifiers and reject the percent-encoded form.
        """
        normalized = self.normalize_id(str(id))
        if not normalized:
            raise ConfigurationError(
                f"{type(self).__name__}.item_path requires a non-empty id."
            )
        entity = self.path.partition("/")[2]
        return f"v3/{entity}/{quote(normalized, safe=':')}"

    def _search_params(
        self,
        *,
        filters: BaseModel | Mapping[str, Any] | None,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        params: Mapping[str, Any] | None,
    ) -> dict[str, Any]:
        if cursor is None and page is not None and page < self.dialect.page_start:
            raise ConfigurationError(
                f"page must be >= {self.dialect.page_start}, got {page}."
            )
        return super()._search_params(
            filters=filters,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            params=params,
        )

    async def facets(
        self,
        *fields: str,
        filters: BaseModel | Mapping[str, Any] | None = None,
        query: str | None = None,
        page_size: int | None = None,
    ) -> dict[str, dict[str, int]]:
        """Return facet counts per field: ``{field: {value: count}}``.

        Requests records plus aggregations, so pass ``page_size`` to bound
        the record part (the API default page size applies otherwise).
        """
        cleaned = [field.strip() for field in fields if field and field.strip()]
        if not cleaned:
            raise ConfigurationError("facets() requires at least one field name.")
        page = await self.search(
            filters,
            query=query,
            page_size=page_size,
            params={"facets": ",".join(cleaned)},
        )
        raw = page.meta.get("facets") or {}
        return {
            field: {value: int(count) for value, count in buckets.items()}
            for field, buckets in raw.items()
            if isinstance(buckets, dict)
        }

    async def group_by(
        self,
        field: str,
        *,
        filters: BaseModel | Mapping[str, Any] | None = None,
        query: str | None = None,
    ) -> dict[str, int]:
        """Return counts per value of ``field`` without fetching records.

        ``group_by`` is an aggregation-only mode: the response carries counts
        and an empty ``results`` list.
        """
        cleaned = field.strip()
        if not cleaned:
            raise ConfigurationError("group_by() requires a non-empty field name.")
        page = await self.search(
            filters, query=query, page_size=1, params={"group_by": cleaned}
        )
        raw = (page.meta.get("facets") or {}).get(cleaned)
        if not isinstance(raw, dict):
            return {}
        return {value: int(count) for value, count in raw.items()}


class DataSourcesResource(GraphResource[DataSource]):
    """V4 data sources endpoint: search, iterate, count, facets, group_by.

    ``get(id)`` reads the V3 by-id route because V4 has no by-id endpoints.
    """

    path = "v4/datasources"
    model = DataSource
    filters_model = DataSourcesFilters


class OrganizationsResource(GraphResource[Organization]):
    """V4 organizations endpoint: search, iterate, count, facets, group_by.

    ``get(id)`` reads the V3 by-id route because V4 has no by-id endpoints.
    """

    path = "v4/organizations"
    model = Organization
    filters_model = OrganizationsFilters

    async def find_variants(
        self,
        names: Sequence[str],
        *,
        country: str | None = None,
        page_size: int | None = None,
    ) -> list[Organization]:
        """Search each name fragment and return deduplicated organizations.

        Records are deduplicated by exact ``id`` keeping the first match;
        ``pending_org_::`` records are kept on purpose. They carry
        organization-project links that the canonical merged record lost,
        which makes them the main source of undercounted org-project
        links, so callers decide how to merge them.
        """
        filters = {"country": country} if country else None
        found: dict[str, Organization] = {}
        for name in names:
            page = await self.search(filters, query=name, page_size=page_size)
            for org in page.results:
                found.setdefault(org.id, org)
        return list(found.values())


class PersonsResource(GraphResource[Person]):
    """V4 persons endpoint: search, iterate, count, facets, group_by.

    ``get(id)`` reads the V3 by-id route because V4 has no by-id endpoints.
    Batch lookups by ORCID use an OR expression over ``ids.original``.
    """

    path = "v4/persons"
    model = Person
    filters_model = PersonsFilters
    batch_size = 50

    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Person:
        """Accept ORCID-shaped ids by resolving them through ``ids.original``.

        V4 has no by-id route and V3 takes internal OpenAIRE ids only. An
        ORCID-shaped id therefore resolves through the ``ids.original``
        filter; internal ids keep the V3 by-id route. Raises
        :class:`NotFoundError` when no person record matches.
        """
        text = str(id).strip()
        if _orcid_shaped(text):
            match = await self.first(
                {"ids.original": normalize_orcid(text)}, select=select, params=params
            )
            if match is None:
                raise NotFoundError(
                    f"No OpenAIRE person record matches ORCID iD "
                    f"{normalize_orcid(text)!r}."
                )
            return match
        return await super().get(id, select=select, params=params)

    def record_keys(self, entity: Person, field: str) -> list[str]:
        if field == "ids.original":
            keys = [normalize_orcid(value) for value in entity.originalId]
            keys.extend(
                normalize_orcid(entry.value)
                for entry in entity.pid
                if entry.typeCode.lower() == "orcid" and entry.value
            )
            return list(dict.fromkeys(keys))
        return super().record_keys(entity, field)

    async def batch_get_by_orcid(
        self,
        orcids: Sequence[str],
        *,
        batch_size: int | None = None,
        concurrency: int = 4,
    ) -> dict[str, Person]:
        """Fetch person records for many ORCID iDs in bounded, concurrent chunks.

        Accepts any spelling ``bibliofabric.ids.normalize_orcid`` handles. Keys
        are hyphenated ORCID iDs; ORCIDs without a person record are absent from
        the result. The request goes out as ``filter=ids.original:a|b|c``.
        """
        normalized = list(dict.fromkeys(normalize_orcid(orcid) for orcid in orcids))
        return await self.batch_get(
            normalized,
            field="ids.original",
            batch_size=batch_size,
            concurrency=concurrency,
        )


class ProjectsResource(GraphResource[Project]):
    """V4 projects endpoint: search, iterate, count, facets, group_by.

    ``get(id)`` reads the V3 by-id route because V4 has no by-id endpoints.
    """

    path = "v4/projects"
    model = Project
    filters_model = ProjectsFilters
    sort_fields = frozenset({"relevance", "start_date", "end_date"})


class LinksResource(ResourceClient[Relation]):
    """``/v3/research-products/links``: relations between research products.

    This route has no cursor and no sort parameter. Page windows are therefore
    not pinned: if the result ordering changes between requests, pages can
    shift and relations can be skipped or duplicated. The iterator stops on an
    empty page or when the reported total has been fetched, which bounds the
    walk but cannot remove that upstream hazard.

    Relation records carry no id and the route has no by-id form, so
    ``get``, ``exists``, and ``batch_get`` raise :class:`ConfigurationError`;
    reach this route through ``client.research_products.search_links()``.
    """

    path = "v3/research-products/links"
    model = Relation
    dialect = LINKS_DIALECT
    filters_model = LinksFilters
    batch_size = 0

    get = unsupported_operation("get", use="client.research_products.search_links()")
    exists = unsupported_operation(
        "exists", use="client.research_products.search_links()"
    )
    batch_get = unsupported_operation(
        "batch_get", use="client.research_products.search_links()"
    )

    async def get_relations_info(self) -> list[RelationInfo]:
        """Return the relation types the links endpoint can produce."""
        response = await self._client.request("GET", f"{self.path}/relations-info")
        payload = self._client.parse_json(response)
        if not isinstance(payload, list):
            raise ValidationError(
                "Expected a JSON list from relations-info.",
                raw=payload,
                error=TypeError(f"Expected list, got {type(payload).__name__}"),
                model_name=RelationInfo.__name__,
                request=response.request,
                response=response,
            )
        return [
            validate_model(
                RelationInfo, entry, request=response.request, response=response
            )
            for entry in payload
        ]


class ResearchProductsResource(GraphResource[ResearchProduct]):
    """V4 research products endpoint: search, iterate, count, facets, group_by.

    ``get(id)`` reads the V3 by-id route because V4 has no by-id endpoints.
    Batch lookups use OR expressions over ``id`` and ``ids.doi``.
    """

    path = "v4/research-products"
    model = ResearchProduct
    filters_model = ResearchProductsFilters
    sort_fields = frozenset(
        {
            "relevance",
            "publication_date",
            "date_of_collection",
            "citation_count",
            "influence",
            "popularity",
            "impulse",
        }
    )
    batch_size = 50

    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> ResearchProduct:
        """Accept DOI-shaped ids by resolving them through ``ids.doi``.

        V4 has no by-id route and V3 takes internal OpenAIRE ids only, which
        cannot be derived from a DOI locally. A DOI-shaped id (bare or a
        resolver URL) therefore resolves through the ``ids.doi`` filter;
        internal ids keep the V3 by-id route. Raises :class:`NotFoundError`
        when no product matches.
        """
        text = str(id).strip()
        if is_doi(text):
            record = await self.first(
                {"ids.doi": normalize_doi(text)}, select=select, params=params
            )
            if record is None:
                raise NotFoundError(
                    f"No OpenAIRE research product matches DOI {normalize_doi(text)!r}."
                )
            return record
        return await super().get(id, select=select, params=params)

    def __init__(self, client: BaseApiClient, links: LinksResource) -> None:
        super().__init__(client)
        self._links = links

    def record_keys(self, entity: ResearchProduct, field: str) -> list[str]:
        if field == "ids.doi":
            # Deduplicated records carry several DOIs; batch_get keeps the requested one.
            return [normalize_doi(doi) for doi in entity.all_dois]
        return super().record_keys(entity, field)

    async def batch_get_by_doi(
        self,
        dois: Sequence[str],
        *,
        batch_size: int | None = None,
        concurrency: int = 4,
    ) -> dict[str, ResearchProduct]:
        """Fetch research products for many DOIs in bounded, concurrent chunks.

        Keys are bare, lowercased DOIs; missing DOIs are absent from the
        result. The request goes out as ``filter=ids.doi:a|b|c``.
        """
        normalized = list(dict.fromkeys(normalize_doi(doi) for doi in dois))
        return await self.batch_get(
            normalized, field="ids.doi", batch_size=batch_size, concurrency=concurrency
        )

    async def by_orcid(self, orcid: str, *, limit: int = 100) -> list[ResearchProduct]:
        """Return research products whose authorship carries ``orcid``.

        Accepts any spelling ``bibliofabric.ids.normalize_orcid`` handles
        (bare, dashed, or an ``https://orcid.org/`` URL); the filter sends
        the hyphenated form via the V4 ``authorships.author.orcid`` field and
        paginates via cursor when ``limit`` exceeds 100.
        """
        page_size = min(limit, self.dialect.max_page_size) if limit > 0 else None
        return await self.collect(
            ResearchProductsFilters(authorships_author_orcid=normalize_orcid(orcid)),
            limit=limit,
            page_size=page_size,
        )

    async def get_fields(
        self,
        ids: Sequence[str],
        fields: Sequence[str],
        *,
        batch_size: int | None = None,
        concurrency: int = 4,
    ) -> list[ResearchProduct]:
        """Sparse-fetch ``fields`` for known ids in bounded, concurrent chunks.

        Combines the V4 ``select`` parameter with an ``id`` OR-filter (at most
        50 ids per chunk). The returned records carry only the requested
        fields; every other model field stays at its default.
        """
        selected = [field.strip() for field in fields if field and field.strip()]
        if not selected:
            raise ConfigurationError("get_fields() requires at least one field name.")
        size = self.batch_size if batch_size is None else batch_size
        if size <= 0 or size > MAX_OR_VALUES:
            raise ConfigurationError(
                f"batch_size must be between 1 and {MAX_OR_VALUES}, got {size}."
            )
        if concurrency <= 0:
            raise ConfigurationError(
                f"concurrency must be positive, got {concurrency}."
            )
        wanted = list(
            dict.fromkeys(norm for raw in ids if (norm := self.normalize_id(raw)))
        )
        if not wanted:
            return []
        chunks = [wanted[start : start + size] for start in range(0, len(wanted), size)]

        async def fetch_chunk(chunk: list[str]) -> list[ResearchProduct]:
            page = await self.search(
                {"id": chunk}, select=selected, page_size=len(chunk)
            )
            return page.results

        chunk_results = await run_bounded(fetch_chunk, chunks, concurrency)
        return [record for group in chunk_results for record in group]

    async def search_links(
        self,
        filters: LinksFilters | Mapping[str, Any] | None = None,
        *,
        page: int | None = None,
        page_size: int | None = None,
    ) -> Page[Relation]:
        """Fetch one page of relations from the Graph links route."""
        return await self._links.search(filters, page=page, page_size=page_size)

    def iterate_links(
        self,
        filters: LinksFilters | Mapping[str, Any] | None = None,
        *,
        page_size: int | None = None,
        limit: int | None = None,
        on_error: OnError = "raise",
        failures: list[tuple[dict[str, Any], Exception]] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
    ) -> AsyncIterator[Relation]:
        """Iterate over all relations matching ``filters``, 99 per page.

        See :class:`LinksResource` for the missing-sort hazard of this
        page-based route.
        """
        return self._links.iterate(
            filters,
            page_size=page_size,
            limit=limit,
            on_error=on_error,
            failures=failures,
            on_page=on_page,
        )

    async def get_relations_info(self) -> list[RelationInfo]:
        """Return the relation types the links endpoint can produce."""
        return await self._links.get_relations_info()


def _records(payload: Any) -> list[Any]:
    """Extract the record list from the shapes the listing endpoints return."""
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for value in payload.values():
            if isinstance(value, list):
                return value
    return []


class _ScholixLinks(ResourceClient[ScholixRelationship]):
    """One version of the Scholexplorer ``Links`` endpoint."""

    model = ScholixRelationship
    dialect = SCHOLIX_DIALECT
    filters_model = ScholixFilters
    batch_size = 0


class ScholixV3Links(_ScholixLinks):
    """``/v3/Links``."""

    path = "v3/Links"


class ScholixV2Links(_ScholixLinks):
    """``/v2/Links``."""

    path = "v2/Links"


class ScholixResource:
    """Scholix link search over the Scholexplorer host (V3 default, V2 fallback).

    Backed by a dedicated internal API client for ``api.scholexplorer.openaire.eu``
    that shares the Graph client's credentials and settings but throttles
    itself to one request per second (the host sends no rate-limit headers).

    V3 is the default surface. Queries carrying ``linkProvider`` are routed to
    V2 because V3 silently ignores ``linkProvider``. Queries carrying
    ``from_date`` or ``to_date`` raise :class:`ConfigurationError` because V3
    returns zero rows for date filters and V2 silently ignores date parameters.
    """

    def __init__(self, client: BaseApiClient) -> None:
        self._v3 = ScholixV3Links(client)
        self._v2 = ScholixV2Links(client)
        self._client = client

    @staticmethod
    def _has_date_filter(filters: ScholixFilters | Mapping[str, Any] | None) -> bool:
        if filters is None:
            return False
        if isinstance(filters, ScholixFilters):
            return filters.from_date is not None or filters.to_date is not None
        return any(
            filters.get(key) is not None
            for key in ("from", "to", "from_date", "to_date")
        )

    @classmethod
    def _reject_date_filter(
        cls, filters: ScholixFilters | Mapping[str, Any] | None
    ) -> None:
        if cls._has_date_filter(filters):
            raise ConfigurationError(
                "Scholexplorer does not support 'from_date'/'to_date' filtering "
                "(V3 returns zero rows for 'from'/'to' and V2 silently ignores "
                "date parameters). Remove 'from_date'/'to_date' from filters and "
                "filter results by 'link_publication_date' client-side, or query "
                "Graph V4 research products with 'from_publication_date' / "
                "'to_publication_date'."
            )

    @staticmethod
    def _has_link_provider(filters: ScholixFilters | Mapping[str, Any] | None) -> bool:
        if filters is None:
            return False
        if isinstance(filters, ScholixFilters):
            return filters.linkProvider is not None
        return filters.get("linkProvider") is not None

    def _select_target(
        self, filters: ScholixFilters | Mapping[str, Any] | None
    ) -> _ScholixLinks:
        self._reject_date_filter(filters)
        if self._has_link_provider(filters):
            return self._v2
        return self._v3

    async def search_links(
        self,
        filters: ScholixFilters | Mapping[str, Any] | None = None,
        *,
        page: int | None = None,
        page_size: int | None = None,
    ) -> Page[ScholixRelationship]:
        """Fetch one page of links as typed records.

        Queries with ``linkProvider`` route to V2 (V3 silently ignores it);
        everything else goes to V3. Passing ``from_date`` or ``to_date`` raises
        :class:`ConfigurationError`.
        """
        target = self._select_target(filters)
        return await target.search(filters, page=page, page_size=page_size)

    def iterate_links(
        self,
        filters: ScholixFilters | Mapping[str, Any] | None = None,
        *,
        page_size: int | None = None,
        limit: int | None = None,
        on_error: OnError = "raise",
        failures: list[tuple[dict[str, Any], Exception]] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
    ) -> AsyncIterator[ScholixRelationship]:
        """Iterate over all matching links, 99 per page.

        See :meth:`search_links` for V2/V3 routing rules and date-filter
        rejection. The route has no cursor, so page windows are not pinned; the
        iterator stops on an empty page or when the reported total has been
        fetched.
        """
        target = self._select_target(filters)
        return target.iterate(
            filters,
            page_size=page_size,
            limit=limit,
            on_error=on_error,
            failures=failures,
            on_page=on_page,
        )

    async def search_links_v2(
        self,
        filters: ScholixFilters | Mapping[str, Any] | None = None,
        *,
        page: int | None = None,
        page_size: int | None = None,
    ) -> Page[ScholixRelationship]:
        """Fetch one page of links from the V2 endpoint.

        Passing ``from_date`` or ``to_date`` raises :class:`ConfigurationError`
        because V2 silently ignores date parameters.
        """
        self._reject_date_filter(filters)
        return await self._v2.search(filters, page=page, page_size=page_size)

    def iterate_links_v2(
        self,
        filters: ScholixFilters | Mapping[str, Any] | None = None,
        *,
        page_size: int | None = None,
        limit: int | None = None,
        on_error: OnError = "raise",
        failures: list[tuple[dict[str, Any], Exception]] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
    ) -> AsyncIterator[ScholixRelationship]:
        """Iterate over all matching links from the V2 endpoint.

        Passing ``from_date`` or ``to_date`` raises :class:`ConfigurationError`
        because V2 silently ignores date parameters.
        """
        self._reject_date_filter(filters)
        return self._v2.iterate(
            filters,
            page_size=page_size,
            limit=limit,
            on_error=on_error,
            failures=failures,
            on_page=on_page,
        )

    async def list_link_providers(
        self, name: str | None = None
    ) -> list[ScholixLinkProvider]:
        """List Scholexplorer link providers (V2)."""
        params = {"name": name} if name is not None else None
        response = await self._client.request("GET", "v2/LinkProvider", params=params)
        payload = self._client.parse_json(response)
        return [
            validate_model(
                ScholixLinkProvider, entry, request=response.request, response=response
            )
            for entry in _records(payload)
        ]

    async def list_link_publishers(
        self, *, in_target: bool = True, name: str | None = None
    ) -> list[ScholixPublisher]:
        """List publishers of source or target objects (V2)."""
        path = "v2/LinkPublisher/inTarget" if in_target else "v2/LinkPublisher/inSource"
        params = {"name": name} if name is not None else None
        response = await self._client.request("GET", path, params=params)
        payload = self._client.parse_json(response)
        return [
            validate_model(
                ScholixPublisher, entry, request=response.request, response=response
            )
            for entry in _records(payload)
        ]

    async def get_kpi(self) -> str:
        """Return the Scholexplorer Prometheus KPI document."""
        response = await self._client.request("GET", "kpi/getKPI")
        return response.text
