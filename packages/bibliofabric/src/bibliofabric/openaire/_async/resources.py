"""Resource clients for the OpenAIRE Graph and Scholexplorer APIs."""

import logging
import re
from collections.abc import AsyncIterator, Callable, Mapping, Sequence
from typing import Any, ClassVar
from urllib.parse import quote

from pydantic import BaseModel, ValidationError as PydanticValidationError

from bibliofabric import (
    BaseApiClient,
    OnError,
    Resource,
    unsupported_operation,
    validate_model,
)
from bibliofabric.exceptions import ConfigurationError, NotFoundError, ValidationError
from bibliofabric.ids import is_doi, normalize_doi, normalize_orcid
from bibliofabric.paging import Page, QueryDialect

from ..dialect import (
    GRAPH_DIALECT,
    GRAPH_V3_DIALECT,
    LINKS_DIALECT,
    MAX_OR_VALUES,
    SCHOLIX_DIALECT,
)
from ..filters import (
    DATA_SOURCES_V3_PARAMS,
    ORGANIZATIONS_V3_PARAMS,
    PERSONS_V3_PARAMS,
    PROJECTS_V3_PARAMS,
    RESEARCH_PRODUCTS_V3_PARAMS,
    GraphFilters,
    LinksFilters,
    ResearchProductsFilters,
    ScholixFilters,
    encode_filter_mapping,
    encode_v3_filter_params,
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


def _coerce_links_filters(
    filters: LinksFilters | Mapping[str, Any] | None,
) -> LinksFilters | None:
    """Validate a plain mapping into :class:`LinksFilters`.

    The model accepts its snake_case field names and their camelCase wire
    spellings (``populate_by_name``), so a caller may use either; an unknown
    key raises :class:`ConfigurationError` naming it, instead of traveling
    to the API as a parameter the route ignores.
    """
    if filters is None or isinstance(filters, LinksFilters):
        return filters
    try:
        return LinksFilters.model_validate(filters)
    except PydanticValidationError as exc:
        unknown = sorted(
            {
                str(error["loc"][0])
                for error in exc.errors()
                if error["type"] == "extra_forbidden"
            }
        )
        if not unknown:
            raise
        valid = sorted(
            spec.alias or name for name, spec in LinksFilters.model_fields.items()
        )
        raise ConfigurationError(
            f"Unknown relations() filter key(s) {unknown}; the links route "
            f"accepts {valid} (camelCase wire names or their snake_case "
            f"field names)."
        ) from exc


def _sort_wire_field(field: str) -> str:
    """Translate a Python sort name into its V4 wire name.

    The API renamed its sort fields together with its filter fields on
    2026-12-09 and now rejects the snake_case form: ``start_date`` is sent as
    ``startDate``. Names without an underscore pass through unchanged.
    """
    head, *rest = field.split("_")
    return head + "".join(part.capitalize() for part in rest)


class GraphResource[E: BaseModel](Resource[E]):
    """Base for the five Graph entity endpoints (V4 filter-based or V3 parameter-based).

    In V4 mode (the default), sends all filter criteria as one ``filter``
    expression and exposes a typed ``facets`` helper. In V3 mode
    (``api_version="v3"``), routes search and iteration to ``v3/<entity>``
    with individual V3 query parameters, ``pageSize``, and ``sortBy``.
    Single-entity ``get()`` always uses the V3 by-id route.
    """

    dialect: ClassVar[QueryDialect] = GRAPH_DIALECT
    sort_fields: ClassVar[frozenset[str]] = frozenset({"relevance"})
    v3_filter_map: ClassVar[Mapping[str, str]] = {}

    def __init__(
        self,
        client: BaseApiClient,
        *,
        path: str | None = None,
        dialect: QueryDialect | None = None,
    ) -> None:
        self._api_version: str = getattr(client.settings, "api_version", "v4")
        resolved_path = path
        resolved_dialect = dialect
        if self._api_version == "v3":
            if resolved_path is None:
                entity = self.path.partition("/")[2] or self.path
                resolved_path = f"v3/{entity}"
            if resolved_dialect is None:
                resolved_dialect = GRAPH_V3_DIALECT
        super().__init__(client, path=resolved_path, dialect=resolved_dialect)

    @property
    def _is_v3(self) -> bool:
        return self._api_version == "v3"

    def _build_filter_params(
        self, filters: BaseModel | Mapping[str, Any] | None
    ) -> dict[str, Any]:
        """Convert filter criteria into V4 ``filter=`` or V3 query parameters.

        In V4 mode, a ``GraphFilters`` model or a plain mapping becomes
        ``field:value`` entries joined with commas; list values become
        pipe-separated ORs. In V3 mode, typed filter fields map onto individual
        V3 query parameters with sequences repeated. Empty filter models and
        empty list entries are omitted.
        """
        if filters is None:
            return {}
        if self._is_v3:
            return encode_v3_filter_params(filters, self.v3_filter_map)
        if isinstance(filters, Mapping):
            expression = encode_filter_mapping(filters)
            return {"filter": expression} if expression else {}
        if isinstance(filters, GraphFilters):
            expression = filters.to_expression()
            return {"filter": expression} if expression else {}
        dumped = filters.model_dump(exclude_none=True, by_alias=True)
        expression = encode_filter_mapping(dumped)
        return {"filter": expression} if expression else {}

    def _format_sort(self, sort: str | Sequence[str]) -> dict[str, str]:
        """Validate sort fields against the entity's allowed fields.

        Accepts ``"citation_count:desc"`` or a list of such entries; the
        direction is optional and defaults to the API default. Fields are
        Python snake_case names and go out in their camelCase wire form
        (``citation_count`` becomes ``citationCount``). V4 sends
        ``sort=citationCount:desc``; V3 sends ``sortBy=citationCount DESC``.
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
                wire_field = _sort_wire_field(field)
                if has_dir:
                    direction = raw_direction.strip().lower()
                    if direction not in ("asc", "desc"):
                        raise ConfigurationError(
                            f"Invalid sort direction {raw_direction!r}; use asc or desc."
                        )
                    if self._is_v3:
                        normalized.append(f"{wire_field} {direction.upper()}")
                    else:
                        normalized.append(f"{wire_field}:{direction}")
                else:
                    normalized.append(wire_field)
        if not normalized:
            return {}
        return {self.dialect.sort_param: ",".join(normalized)}

    def _build_batch_params(self, field: str, values: Sequence[str]) -> dict[str, Any]:
        """Encode one batch chunk as a V4 OR expression or V3 repeated params."""
        if self._is_v3:
            v3_field = self.v3_filter_map.get(field, field)
            return {v3_field: list(values)}
        if len(values) > MAX_OR_VALUES:
            raise ConfigurationError(
                f"Batch chunk for {field!r} has {len(values)} values; "
                f"OpenAIRE V4 accepts at most {MAX_OR_VALUES} OR values per field."
            )
        return {"filter": f"{field}:{'|'.join(values)}"}

    def _item_path(self, id: str | int) -> str:
        """Return the V3 by-id path for ``id``; V4 has no by-id route.

        Colons stay unencoded: the V3 by-id routes expect the raw
        ``prefix::suffix`` identifiers and reject the percent-encoded form.
        """
        normalized = self._normalize_id(str(id))
        if not normalized:
            raise ConfigurationError(
                f"{type(self).__name__}._item_path requires a non-empty id."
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
        Supported on Graph API V4 only.
        """
        if self._is_v3:
            raise ConfigurationError(
                "facets() is only supported on OpenAIRE Graph API v4; "
                "configure api_version='v4' to request facets."
            )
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


class DataSourcesResource(GraphResource[DataSource]):
    """Data sources endpoint: search, iterate, count, facets (V4).

    ``get(id)`` reads the V3 by-id route because V4 has no by-id endpoints.
    """

    path = "v4/datasources"
    model = DataSource
    v3_filter_map = DATA_SOURCES_V3_PARAMS


class OrganizationsResource(GraphResource[Organization]):
    """Organizations endpoint: search, iterate, count, facets (V4).

    ``get(id)`` reads the V3 by-id route because V4 has no by-id endpoints.
    """

    path = "v4/organizations"
    model = Organization
    v3_filter_map = ORGANIZATIONS_V3_PARAMS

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
        filters = {"countryCode": country} if country else None
        found: dict[str, Organization] = {}
        for name in names:
            page = await self.search(filters, query=name, page_size=page_size)
            for org in page.results:
                found.setdefault(org.id, org)
        return list(found.values())


class PersonsResource(GraphResource[Person]):
    """Persons endpoint: search, iterate, count, facets (V4).

    ``get(id)`` reads the V3 by-id route because V4 has no by-id endpoints.
    Batch lookups by ORCID use ``originalId``.
    """

    path = "v4/persons"
    model = Person
    v3_filter_map = PERSONS_V3_PARAMS

    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> Person:
        """Accept ORCID-shaped ids by resolving them through ``originalId``.

        V4 has no by-id route and V3 takes internal OpenAIRE ids only. An
        ORCID-shaped id therefore resolves through the ``originalId``
        filter; internal ids keep the V3 by-id route. Raises
        :class:`NotFoundError` when no person record matches.
        """
        text = str(id).strip()
        if _orcid_shaped(text):
            match = await self.first(
                {"originalId": normalize_orcid(text)}, select=select, params=params
            )
            if match is None:
                raise NotFoundError(
                    f"No OpenAIRE person record matches ORCID iD "
                    f"{normalize_orcid(text)!r}."
                )
            return match
        return await super().get(id, select=select, params=params)

    def _record_keys(self, entity: Person, field: str) -> list[str]:
        if field == "originalId":
            keys = [normalize_orcid(value) for value in entity.original_ids]
            keys.extend(
                normalize_orcid(entry.value)
                for entry in entity.pid
                if entry.type_code.lower() == "orcid" and entry.value
            )
            return list(dict.fromkeys(keys))
        return super()._record_keys(entity, field)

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
        the result. The request goes out as ``filter=originalId:a|b|c``.
        """
        normalized = list(dict.fromkeys(normalize_orcid(orcid) for orcid in orcids))
        return await self.batch_get(
            normalized,
            field="originalId",
            batch_size=batch_size,
            concurrency=concurrency,
        )


class ProjectsResource(GraphResource[Project]):
    """Projects endpoint: search, iterate, count, facets (V4).

    ``get(id)`` reads the V3 by-id route because V4 has no by-id endpoints.
    """

    path = "v4/projects"
    model = Project
    v3_filter_map = PROJECTS_V3_PARAMS
    sort_fields = frozenset({"relevance", "start_date", "end_date"})


class LinksResource(Resource[Relation]):
    """``/v3/research-products/links``: relations between research products.

    This route has no cursor and no sort parameter. Page windows are therefore
    not pinned: if the result ordering changes between requests, pages can
    shift and relations can be skipped or duplicated. The iterator stops on an
    empty page or when the reported total has been fetched, which bounds the
    walk but cannot remove that upstream hazard.

    Relation records carry no id and the route has no by-id form, so
    ``get``, ``exists``, and ``batch_get`` raise :class:`ConfigurationError`;
    reach this route through ``client.research_products.relations()``.
    """

    path = "v3/research-products/links"
    model = Relation
    dialect = LINKS_DIALECT
    batch_size = 0

    get = unsupported_operation("get", use="client.research_products.relations()")
    exists = unsupported_operation("exists", use="client.research_products.relations()")
    batch_get = unsupported_operation(
        "batch_get", use="client.research_products.relations()"
    )

    async def relation_types(self) -> list[RelationInfo]:
        """Return the relation types the links endpoint can produce."""
        response = await self._client.request("GET", f"{self.path}/relations-info")
        payload = self._client._parse_body(response)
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
    """Research products endpoint: search, iterate, count, facets (V4).

    ``get(id)`` reads the V3 by-id route because V4 has no by-id endpoints.
    Batch lookups use ``id`` and ``pids.value`` (``pid`` on V3).
    """

    path = "v4/research-products"
    model = ResearchProduct
    v3_filter_map = RESEARCH_PRODUCTS_V3_PARAMS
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

    def __init__(self, client: BaseApiClient) -> None:
        super().__init__(client)
        self._links = LinksResource(client)

    async def get(
        self,
        id: str | int,
        *,
        select: Sequence[str] | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> ResearchProduct:
        """Accept DOI-shaped ids by resolving them through ``pids.value``.

        V4 has no by-id route and V3 takes internal OpenAIRE ids only, which
        cannot be derived from a DOI locally. A DOI-shaped id (bare or a
        resolver URL) therefore resolves through the ``pids.value`` filter,
        the field the live ``?filter=help`` list documents for pids (its
        predecessor ``ids.doi`` left the API on 2026-12); internal ids keep
        the V3 by-id route. Raises :class:`NotFoundError` when no product
        matches.
        """
        text = str(id).strip()
        if is_doi(text):
            record = await self.first(
                {"pids.value": normalize_doi(text)}, select=select, params=params
            )
            if record is None:
                raise NotFoundError(
                    f"No OpenAIRE research product matches DOI {normalize_doi(text)!r}."
                )
            return record
        return await super().get(id, select=select, params=params)

    def _record_keys(self, entity: ResearchProduct, field: str) -> list[str]:
        if field == "pids.value":
            # Deduplicated records carry several DOIs; batch_get keeps the requested one.
            return [normalize_doi(doi) for doi in entity.all_dois]
        return super()._record_keys(entity, field)

    async def batch_get_by_doi(
        self,
        dois: Sequence[str],
        *,
        batch_size: int | None = None,
        concurrency: int = 4,
    ) -> dict[str, ResearchProduct]:
        """Fetch research products for many DOIs in bounded, concurrent chunks.

        Keys are bare, lowercased DOIs; missing DOIs are absent from the
        result. The request goes out as ``filter=pids.value:a|b|c``.
        """
        normalized = list(dict.fromkeys(normalize_doi(doi) for doi in dois))
        return await self.batch_get(
            normalized,
            field="pids.value",
            batch_size=batch_size,
            concurrency=concurrency,
        )

    async def by_orcid(self, orcid: str, *, limit: int = 100) -> list[ResearchProduct]:
        """Return research products whose authorship carries ``orcid``.

        Accepts any spelling ``bibliofabric.ids.normalize_orcid`` handles
        (bare, dashed, or an ``https://orcid.org/`` URL); the filter sends
        the hyphenated form via the V4 ``authors.pid.id.orcid`` field and
        paginates via cursor when ``limit`` exceeds 100.
        """
        page_size = min(limit, self.dialect.max_page_size) if limit > 0 else None
        return await self.collect(
            ResearchProductsFilters(authors_pid_id_orcid=normalize_orcid(orcid)),
            limit=limit,
            page_size=page_size,
        )

    async def relations(
        self,
        filters: LinksFilters | Mapping[str, Any] | None = None,
        *,
        page: int | None = None,
        page_size: int | None = None,
    ) -> Page[Relation]:
        """Fetch one page of relations from the Graph links route.

        Plain-dict filters validate into :class:`LinksFilters`, so a key
        works in either its snake_case field name or its camelCase wire
        spelling; an unknown key raises :class:`ConfigurationError`.
        """
        return await self._links.search(
            _coerce_links_filters(filters), page=page, page_size=page_size
        )

    def iterate_relations(
        self,
        filters: LinksFilters | Mapping[str, Any] | None = None,
        *,
        page_size: int | None = None,
        limit: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
    ) -> AsyncIterator[Relation]:
        """Iterate over all relations matching ``filters``, 99 per page.

        Dict filters coerce like :meth:`relations`. See
        :class:`LinksResource` for the missing-sort hazard of this
        page-based route.
        """
        return self._links.iterate(
            _coerce_links_filters(filters),
            page_size=page_size,
            limit=limit,
            on_error=on_error,
            failures=failures,
            on_page=on_page,
        )

    async def relation_types(self) -> list[RelationInfo]:
        """Return the relation types the links endpoint can produce."""
        return await self._links.relation_types()


def _records(payload: Any) -> list[Any]:
    """Extract the record list from the shapes the listing endpoints return."""
    if isinstance(payload, list):
        return payload
    if isinstance(payload, dict):
        for value in payload.values():
            if isinstance(value, list):
                return value
    return []


#: Scholix query parameters keyed by their ``ScholixFilters`` field name.
#: Dict filters may spell a criterion either way; serialization maps the
#: snake_case field names onto the camelCase query parameters the model
#: aliases already use.
_SCHOLIX_PARAM_ALIASES: dict[str, str] = {
    name: field.alias or name for name, field in ScholixFilters.model_fields.items()
}

#: The pid parameters Scholexplorer matches as literal strings.
_SCHOLIX_PID_PARAMS = ("sourcePid", "targetPid")


def _rename_scholix_keys(filters: Mapping[str, Any]) -> dict[str, Any]:
    """Map snake_case :class:`ScholixFilters` field names onto the wire names.

    Unknown keys pass through untouched. When a key is present in both
    spellings the wire name wins and the field-name entry is dropped, so no
    criterion silently travels under a name the route ignores.
    """
    renamed = dict(filters)
    for name, alias in _SCHOLIX_PARAM_ALIASES.items():
        if name == alias or name not in renamed:
            continue
        value = renamed.pop(name)
        if alias not in renamed:
            renamed[alias] = value
    return renamed


def _normalize_pid_value(value: Any) -> Any:
    """Strip resolver prefixes from one DOI-shaped pid, keep everything else."""
    if isinstance(value, str) and is_doi(value):
        return normalize_doi(value)
    return value


class _ScholixLinks(Resource[ScholixRelationship]):
    """One version of the Scholexplorer ``Links`` endpoint."""

    model = ScholixRelationship
    dialect = SCHOLIX_DIALECT
    batch_size = 0

    def _build_filter_params(
        self, filters: BaseModel | Mapping[str, Any] | None
    ) -> dict[str, Any]:
        """Serialize filters; normalize and repeat DOI-shaped pid values.

        Scholexplorer matches PIDs as literal strings, so a DOI resolver URL
        or ``doi:`` prefix matches nothing: every element of ``sourcePid`` and
        ``targetPid`` normalizes here, before any joining, so resolver URLs in
        a list value cannot sneak through. A sequence value sends one
        parameter per element (repeated ``targetPid=...``), matching the
        repeated-parameter form the rest of the route uses. Model filters
        arrive dumped by alias; dict filters may spell known criteria with
        either the model's field names or the wire names. Non-DOI pids
        (PMIDs, handles, other URLs) pass through unchanged.
        """
        prepared: BaseModel | Mapping[str, Any] | None = filters
        if isinstance(prepared, Mapping):
            prepared = _rename_scholix_keys(prepared)
        params: dict[str, Any] = super()._build_filter_params(prepared)
        for key in _SCHOLIX_PID_PARAMS:
            value = params.get(key)
            if value is None:
                continue
            raw = prepared.get(key) if isinstance(prepared, Mapping) else None
            if isinstance(raw, Sequence) and not isinstance(raw, str | bytes):
                params[key] = [
                    _normalize_pid_value(item) for item in raw if item is not None
                ]
            else:
                params[key] = _normalize_pid_value(value)
        return params


class _ScholixV3Links(_ScholixLinks):
    """``/v3/Links``."""

    path = "v3/Links"


class _ScholixV2Links(_ScholixLinks):
    """``/v2/Links``."""

    path = "v2/Links"


class ScholixResource:
    """Scholix link search over the Scholexplorer host (V3 default, V2 fallback).

    Backed by a dedicated internal API client for ``api.scholexplorer.openaire.eu``
    that shares the Graph client's credentials and settings but throttles
    itself to one request per second (the host sends no rate-limit headers).

    V3 is the default surface. Queries carrying ``link_provider`` are routed to
    V2 because V3 silently ignores ``link_provider``. Queries carrying
    ``from_date`` or ``to_date`` raise :class:`ConfigurationError` because V3
    returns zero rows for date filters and V2 silently ignores date parameters.
    """

    def __init__(self, client: BaseApiClient) -> None:
        self._v3 = _ScholixV3Links(client)
        self._v2 = _ScholixV2Links(client)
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
            return filters.link_provider is not None
        return any(
            filters.get(key) is not None for key in ("linkProvider", "link_provider")
        )

    def _select_target(
        self, filters: ScholixFilters | Mapping[str, Any] | None
    ) -> _ScholixLinks:
        self._reject_date_filter(filters)
        if self._has_link_provider(filters):
            return self._v2
        return self._v3

    async def search(
        self,
        filters: ScholixFilters | Mapping[str, Any] | None = None,
        *,
        page: int | None = None,
        page_size: int | None = None,
    ) -> Page[ScholixRelationship]:
        """Fetch one page of links as typed records.

        Queries with ``link_provider`` route to V2 (V3 silently ignores it);
        everything else goes to V3. Passing ``from_date`` or ``to_date`` raises
        :class:`ConfigurationError`.
        """
        target = self._select_target(filters)
        return await target.search(filters, page=page, page_size=page_size)

    def iterate(
        self,
        filters: ScholixFilters | Mapping[str, Any] | None = None,
        *,
        page_size: int | None = None,
        limit: int | None = None,
        on_error: OnError = "raise",
        failures: list[ValidationError] | None = None,
        on_page: Callable[[int, str | None], Any] | None = None,
    ) -> AsyncIterator[ScholixRelationship]:
        """Iterate over all matching links, 99 per page.

        See :meth:`search` for V2/V3 routing rules and date-filter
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

    async def list_link_providers(
        self, name: str | None = None
    ) -> list[ScholixLinkProvider]:
        """List Scholexplorer link providers (V2)."""
        params = {"name": name} if name is not None else None
        response = await self._client.request("GET", "v2/LinkProvider", params=params)
        payload = self._client._parse_body(response)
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
        payload = self._client._parse_body(response)
        return [
            validate_model(
                ScholixPublisher, entry, request=response.request, response=response
            )
            for entry in _records(payload)
        ]

    async def kpi(self) -> str:
        """Return the Scholexplorer Prometheus KPI document."""
        response = await self._client.request("GET", "kpi/getKPI")
        return response.text
