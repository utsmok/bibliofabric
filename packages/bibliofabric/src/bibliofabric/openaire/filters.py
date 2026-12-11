"""Filter models for the OpenAIRE Graph V4 filter-based queries, the Graph
links route, and the Scholexplorer API.

The five entity filter models describe the V4 single ``filter=`` expression:
each attribute becomes one ``field:value`` entry (comma is AND, ``|`` is OR
within a field, ``!`` negates, and ``>``/``<`` compare). Dotted or camelCase
V4 field names are expressed through pydantic aliases (``ids_doi`` sends
``ids.doi``). Python names are the wire names lower-snake-cased: dots and
camelCase humps become underscores, so ``funding.funder.shortname`` is
``funding_funder_shortname``. The one exception is ``default_search`` (wire
name ``default``), because ``default`` is a Python keyword.

The wire names come from the API's own ``<endpoint>?filter=help`` lists. The
API renamed its filter (and sort) fields on 2026-12-09 and answers 400
``Unknown filter field`` for the old snake_case names;
``packages/bibliofabric/examples/openaire/check_filters.py`` re-checks the
models against the live lists. The ``LinksFilters`` and ``ScholixFilters``
models instead map one attribute to one query parameter, as those routes
accept individual parameters.
"""

from collections.abc import Mapping, Sequence
from datetime import date
from typing import Any, Literal, TypeAlias

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric.exceptions import ConfigurationError
from bibliofabric.filters import IntFilter, StrFilter

from .dialect import MAX_OR_VALUES

V4_ENTITY_TYPES = Literal["publication", "dataset", "software", "other"]
V4_PROJECT_STATUS = Literal["completed", "ongoing", "planned"]

# Shared value unions come from the core; ``DateFilter`` stays client-local.
# Plain ``TypeAlias`` assignments, not ``type`` statements: pydantic builds a
# schema from a PEP 695 alias only from 2.10 on, and the declared floor is 2.9.
DateFilter: TypeAlias = date | str


def encode_filter_value(value: Any, *, field: str | None = None) -> str:
    """Encode one filter value: booleans, dates, and OR-sequences become strings.

    Strings pass through untouched so range operators such as ``">100"`` or
    negations such as ``"!other"`` survive verbatim. Enforces the OpenAIRE V4
    per-field cap of 50 pipe-separated OR values.
    """
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Sequence) and not isinstance(value, str | bytes):
        items = [encode_filter_value(entry, field=field) for entry in value]
        items = [item for item in items if item]
        if len(items) > MAX_OR_VALUES:
            label = f"Filter field {field!r}" if field else "Filter field"
            raise ConfigurationError(
                f"{label} has {len(items)} OR values; OpenAIRE V4 accepts at most "
                f"{MAX_OR_VALUES} pipe-separated values per field."
            )
        return "|".join(items)
    rendered = str(value)
    if "|" in rendered:
        parts = rendered.split("|")
        if len(parts) > MAX_OR_VALUES:
            label = f"Filter field {field!r}" if field else "Filter field"
            raise ConfigurationError(
                f"{label} has {len(parts)} OR values; OpenAIRE V4 accepts at most "
                f"{MAX_OR_VALUES} pipe-separated values per field."
            )
    return rendered


def encode_filter_mapping(items: Mapping[str, Any]) -> str:
    """Serialize a mapping of ``field -> value`` into one V4 ``filter`` string.

    ``None`` entries and empty sequences are omitted so invalid ``field:``
    predicates are never sent.
    """
    parts: list[str] = []
    for field, value in items.items():
        if value is None:
            continue
        if (
            isinstance(value, Sequence)
            and not isinstance(value, str | bytes)
            and not value
        ):
            continue
        encoded = encode_filter_value(value, field=field)
        if not encoded:
            continue
        parts.append(f"{field}:{encoded}")
    return ",".join(parts)


class GraphFilters(BaseModel):
    """Base class for V4 entity filter models.

    Unknown extra keys serialize into the ``filter`` expression under the
    name they were given, so a filter the API introduces later keeps working
    before the model learns it.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    def to_expression(self) -> str:
        """Dump the set fields into one V4 ``filter`` expression."""
        dumped = self.model_dump(exclude_none=True, by_alias=True)
        return encode_filter_mapping(dumped)


class ResearchProductsFilters(GraphFilters):
    """V4 filters for ``/v4/research-products``.

    Value strings may carry the operators the API accepts: a leading ``!``
    negates, ``>``/``<`` compare on date and numeric fields such as
    ``indicators_citation_impact_citation_count``, sequences join with ``|``
    for OR within a field (up to 50 values), and ``from_``/``to_`` pairs bound
    ranges.
    """

    id: StrFilter | None = None
    ids_doi: StrFilter | None = Field(default=None, alias="ids.doi")
    ids_pmid: StrFilter | None = Field(default=None, alias="ids.pmid")
    ids_pmcid: StrFilter | None = Field(default=None, alias="ids.pmcid")
    ids_arxiv: StrFilter | None = Field(default=None, alias="ids.arxiv")
    ids_handle: StrFilter | None = Field(default=None, alias="ids.handle")
    original_ids: StrFilter | None = Field(default=None, alias="originalIds")
    pids_value: StrFilter | None = Field(default=None, alias="pids.value")
    type: V4_ENTITY_TYPES | str | Sequence[str] | None = None
    instances_type: StrFilter | None = Field(default=None, alias="instances.type")
    subjects_subject_value: StrFilter | None = Field(
        default=None, alias="subjects.subject.value"
    )
    sdg: StrFilter | None = None
    fos: StrFilter | None = None
    from_publication_date: DateFilter | None = Field(
        default=None, alias="fromPublicationDate"
    )
    to_publication_date: DateFilter | None = Field(
        default=None, alias="toPublicationDate"
    )
    from_publication_year: int | None = Field(default=None, alias="fromPublicationYear")
    to_publication_year: int | None = Field(default=None, alias="toPublicationYear")
    date_of_collection: DateFilter | None = Field(
        default=None, alias="dateOfCollection"
    )
    main_title: str | None = Field(default=None, alias="mainTitle")
    descriptions: str | None = None
    default_search: str | None = Field(default=None, alias="default")
    authors_full_name: StrFilter | None = Field(default=None, alias="authors.fullName")
    authors_pid_id_orcid: StrFilter | None = Field(
        default=None, alias="authors.pid.id.orcid"
    )
    organizations_pids_value: StrFilter | None = Field(
        default=None, alias="organizations.pids.value"
    )
    countries_code: StrFilter | None = Field(default=None, alias="countries.code")
    country_continent: StrFilter | None = Field(default=None, alias="countryContinent")
    is_global_south: bool | None = Field(default=None, alias="isGlobalSouth")
    has_doi: bool | None = Field(default=None, alias="hasDoi")
    has_pmid: bool | None = Field(default=None, alias="hasPmid")
    has_pmcid: bool | None = Field(default=None, alias="hasPmcid")
    has_arxiv: bool | None = Field(default=None, alias="hasArxiv")
    has_handle: bool | None = Field(default=None, alias="hasHandle")
    has_orcid: bool | None = Field(default=None, alias="hasOrcid")
    has_abstract: bool | None = Field(default=None, alias="hasAbstract")
    has_grant: bool | None = Field(default=None, alias="hasGrant")
    has_licence: bool | None = Field(default=None, alias="hasLicence")
    best_access_right_label: StrFilter | None = Field(
        default=None, alias="bestAccessRight.label"
    )
    open_access_color: StrFilter | None = Field(default=None, alias="openAccessColor")
    is_green: bool | None = Field(default=None, alias="isGreen")
    is_peer_reviewed: bool | None = Field(default=None, alias="isPeerReviewed")
    is_in_diamond_journal: bool | None = Field(default=None, alias="isInDiamondJournal")
    is_publicly_funded: bool | None = Field(default=None, alias="isPubliclyFunded")
    indicators_citation_impact_influence_class: StrFilter | None = Field(
        default=None, alias="indicators.citationImpact.influenceClass"
    )
    indicators_citation_impact_popularity_class: StrFilter | None = Field(
        default=None, alias="indicators.citationImpact.popularityClass"
    )
    indicators_citation_impact_impulse_class: StrFilter | None = Field(
        default=None, alias="indicators.citationImpact.impulseClass"
    )
    indicators_citation_impact_citation_class: StrFilter | None = Field(
        default=None, alias="indicators.citationImpact.citationClass"
    )
    indicators_citation_impact_citation_count: int | str | None = Field(
        default=None, alias="indicators.citationImpact.citationCount"
    )
    publisher: StrFilter | None = None
    instances_hosted_by_key: StrFilter | None = Field(
        default=None, alias="instances.hostedBy.key"
    )
    collected_from_key: StrFilter | None = Field(
        default=None, alias="collectedFrom.key"
    )
    projects_id: StrFilter | None = Field(default=None, alias="projects.id")
    projects_code: StrFilter | None = Field(default=None, alias="projects.code")
    links_funding_funder_shortname: StrFilter | None = Field(
        default=None, alias="links.funding.funder.shortname"
    )
    funding_stream_id: StrFilter | None = Field(default=None, alias="fundingStreamId")
    organizations_id: StrFilter | None = Field(default=None, alias="organizations.id")
    communities_code: StrFilter | None = Field(default=None, alias="communities.code")
    language_label: StrFilter | None = Field(default=None, alias="language.label")


class ProjectsFilters(GraphFilters):
    """V4 filters for ``/v4/projects``."""

    id: StrFilter | None = None
    code: StrFilter | None = None
    acronym: StrFilter | None = None
    pid: StrFilter | None = None
    call_identifier: StrFilter | None = Field(default=None, alias="callIdentifier")
    project_status: V4_PROJECT_STATUS | str | Sequence[str] | None = Field(
        default=None, alias="projectStatus"
    )
    title: str | None = Field(default=None, alias="title")
    keywords: str | None = Field(default=None, alias="keywords")
    default_search: str | None = Field(default=None, alias="default")
    funder: StrFilter | None = None
    funding_funder_shortname: StrFilter | None = Field(
        default=None, alias="funding.funder.shortname"
    )
    funding_stream_id: StrFilter | None = Field(default=None, alias="fundingStreamId")
    funding_level0_id: StrFilter | None = Field(default=None, alias="funding.level0.id")
    funding_level1_id: StrFilter | None = Field(default=None, alias="funding.level1.id")
    funding_level2_id: StrFilter | None = Field(default=None, alias="funding.level2.id")
    country: StrFilter | None = None
    country_continent: StrFilter | None = Field(default=None, alias="countryContinent")
    is_global_south: bool | None = Field(default=None, alias="isGlobalSouth")
    open_access_mandate_for_publications: bool | None = Field(
        default=None, alias="openAccessMandateForPublications"
    )
    from_start_date: DateFilter | None = Field(default=None, alias="fromStartDate")
    to_start_date: DateFilter | None = Field(default=None, alias="toStartDate")
    from_end_date: DateFilter | None = Field(default=None, alias="fromEndDate")
    to_end_date: DateFilter | None = Field(default=None, alias="toEndDate")
    start_year: IntFilter | None = Field(default=None, alias="startYear")
    end_year: IntFilter | None = Field(default=None, alias="endYear")
    active_year: IntFilter | None = Field(default=None, alias="activeYear")
    organization_id: StrFilter | None = Field(default=None, alias="organizationId")
    organization_name: StrFilter | None = Field(default=None, alias="organizationName")
    organization_country: StrFilter | None = Field(
        default=None, alias="organizationCountry"
    )
    community_id: StrFilter | None = Field(default=None, alias="communityId")
    collected_from_id: StrFilter | None = Field(default=None, alias="collectedFromId")


class OrganizationsFilters(GraphFilters):
    """V4 filters for ``/v4/organizations``."""

    id: StrFilter | None = None
    pid: StrFilter | None = None
    legal_name: str | None = Field(default=None, alias="legalName")
    legal_short_name: str | None = Field(default=None, alias="legalShortName")
    default_search: str | None = Field(default=None, alias="default")
    country_code: StrFilter | None = Field(default=None, alias="countryCode")
    country_continent: StrFilter | None = Field(default=None, alias="countryContinent")
    is_global_south: bool | None = Field(default=None, alias="isGlobalSouth")
    community_id: StrFilter | None = Field(default=None, alias="communityId")
    collected_from_key: StrFilter | None = Field(
        default=None, alias="collectedFrom.key"
    )


class DataSourcesFilters(GraphFilters):
    """V4 filters for ``/v4/datasources``."""

    id: StrFilter | None = None
    pid: StrFilter | None = None
    official_name: str | None = Field(default=None, alias="officialName")
    english_name: str | None = Field(default=None, alias="englishName")
    default_search: str | None = Field(default=None, alias="default")
    type: StrFilter | None = None
    subjects: StrFilter | None = None
    content_types: StrFilter | None = Field(default=None, alias="contentTypes")
    eoscdatasourcetype_label: StrFilter | None = Field(
        default=None, alias="eoscdatasourcetype.label"
    )
    jurisdiction_label: StrFilter | None = Field(
        default=None, alias="jurisdiction.label"
    )
    thematic: bool | None = None
    languages: StrFilter | None = None
    country: StrFilter | None = None
    country_continent: StrFilter | None = Field(default=None, alias="countryContinent")
    is_global_south: bool | None = Field(default=None, alias="isGlobalSouth")
    compatibility_id: StrFilter | None = Field(default=None, alias="compatibilityId")
    compatibility_name: StrFilter | None = Field(
        default=None, alias="compatibilityName"
    )
    organization_id: StrFilter | None = Field(default=None, alias="organizationId")
    community_id: StrFilter | None = Field(default=None, alias="communityId")
    collected_from_key: StrFilter | None = Field(
        default=None, alias="collectedFrom.key"
    )
    collected_from_value: StrFilter | None = Field(
        default=None, alias="collectedFrom.value"
    )


class PersonsFilters(GraphFilters):
    """V4 filters for ``/v4/persons``."""

    id: StrFilter | None = None
    original_id: StrFilter | None = Field(default=None, alias="originalId")
    given_name: StrFilter | None = Field(default=None, alias="givenName")
    last_name: StrFilter | None = Field(default=None, alias="lastName")
    default_search: str | None = Field(default=None, alias="default")


class LinksFilters(BaseModel):
    """Query parameters for the Graph ``/v3/research-products/links`` route.

    This route takes individual parameters (not the V4 filter expression), so
    each attribute maps to one query parameter. Unknown extra keys pass
    through as query parameters under the name they were given.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    source_pid: str | None = Field(
        default=None,
        alias="sourcePid",
        description="Source persistent identifier, e.g. a DOI",
    )
    target_pid: str | None = Field(
        default=None,
        alias="targetPid",
        description="Target persistent identifier",
    )
    source_publisher: str | None = Field(
        default=None,
        alias="sourcePublisher",
        description="Source publisher name",
    )
    target_publisher: str | None = Field(
        default=None,
        alias="targetPublisher",
        description="Target publisher name",
    )
    source_type: V4_ENTITY_TYPES | None = Field(default=None, alias="sourceType")
    target_type: V4_ENTITY_TYPES | None = Field(default=None, alias="targetType")
    relation: str | None = Field(
        default=None, description="Relationship type, e.g. IsSupplementTo"
    )
    from_date: DateFilter | None = Field(
        default=None, alias="from", description="YYYY or YYYY-MM-DD"
    )
    to_date: DateFilter | None = Field(
        default=None, alias="to", description="YYYY or YYYY-MM-DD"
    )


class ScholixFilters(BaseModel):
    """Query parameters for the Scholexplorer ``Links`` endpoints (V3 and V2).

    One of ``source_pid``, ``target_pid``, ``source_publisher``,
    ``target_publisher``, ``source_type``, or ``target_type`` is required.
    ``link_provider`` is supported on V2 only (V3 silently ignores it), so
    queries carrying ``link_provider`` are routed to V2 automatically.
    ``from_date``/``to_date`` are rejected by :class:`ScholixResource` with
    :class:`ConfigurationError` because V3 returns zero rows for them and V2
    silently ignores them (see ``docs/openaire/quirks.md``). Unknown extra
    keys pass through as query parameters under the name they were given.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    source_pid: str | None = Field(default=None, alias="sourcePid")
    target_pid: str | None = Field(default=None, alias="targetPid")
    source_publisher: str | None = Field(default=None, alias="sourcePublisher")
    target_publisher: str | None = Field(default=None, alias="targetPublisher")
    source_type: Literal["Publication", "Dataset", "Software", "Other"] | None = Field(
        default=None, alias="sourceType"
    )
    target_type: Literal["Publication", "Dataset", "Software", "Other"] | None = Field(
        default=None, alias="targetType"
    )
    relation: str | None = None
    link_provider: str | None = Field(default=None, alias="linkProvider")
    from_date: DateFilter | None = Field(
        default=None, alias="from", description="YYYY or YYYY-MM-DD"
    )
    to_date: DateFilter | None = Field(
        default=None, alias="to", description="YYYY or YYYY-MM-DD"
    )


__all__ = [
    "DataSourcesFilters",
    "DateFilter",
    "GraphFilters",
    "LinksFilters",
    "IntFilter",
    "OrganizationsFilters",
    "PersonsFilters",
    "ProjectsFilters",
    "ResearchProductsFilters",
    "ScholixFilters",
    "StrFilter",
    "encode_filter_mapping",
    "encode_filter_value",
]
