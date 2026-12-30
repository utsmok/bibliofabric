"""Filter models for the OpenAIRE Graph V4 filter-based queries, the Graph
links route, and the Scholexplorer API.

The five entity filter models describe the V4 single ``filter=`` expression:
each attribute becomes one ``field:value`` entry (comma is AND, ``|`` is OR
within a field, ``!`` negates, and ``>``/``<`` compare). Dotted or camelCase
V4 field names are expressed through pydantic aliases (``pids_value`` sends
``pids.value``). Python names are the wire names lower-snake-cased: dots and
camelCase humps become underscores, so ``funding.funder.shortname`` is
``funding_funder_shortname``. The one exception is ``default_search`` (wire
name ``default``), because ``default`` is a Python keyword.

The wire names come from the API's own ``<endpoint>?filter=help`` lists. The
API renamed those fields on 2026-12-09 and again in mid-December 2026 (the
``ids.*`` family became ``pids.value``), and answers 400 ``Unknown filter
field`` for the old names;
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


def _encode_v3_scalar(value: Any) -> str:
    """Serialize one scalar value for an OpenAIRE Graph V3 query parameter."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


def encode_v3_filter_params(
    filters: BaseModel | Mapping[str, Any] | None,
    param_map: Mapping[str, str],
) -> dict[str, Any]:
    """Serialize a filter model or mapping into OpenAIRE V3 query parameters.

    Known V4 wire names (and snake_case field names included in ``param_map``)
    translate to their V3 query parameter names; unknown keys pass through
    unchanged. ``None`` values and empty sequences are omitted, booleans
    serialize as ``"true"``/``"false"``, dates serialize as ISO-8601 strings,
    and sequences serialize as lists of strings so ``httpx`` repeats the
    parameter (``key=a&key=b``).
    """
    if filters is None:
        return {}
    if isinstance(filters, BaseModel):
        items: Mapping[str, Any] = filters.model_dump(exclude_none=True, by_alias=True)
    else:
        items = filters
    params: dict[str, Any] = {}
    for raw_key, value in items.items():
        if value is None:
            continue
        target_key = param_map.get(raw_key, raw_key)
        if isinstance(value, Sequence) and not isinstance(value, str | bytes):
            encoded_list = [
                _encode_v3_scalar(entry) for entry in value if entry is not None
            ]
            encoded_list = [item for item in encoded_list if item]
            if not encoded_list:
                continue
            existing = params.get(target_key)
            if existing is None:
                params[target_key] = encoded_list
            elif isinstance(existing, list):
                existing.extend(encoded_list)
            else:
                params[target_key] = [existing, *encoded_list]
        else:
            encoded = _encode_v3_scalar(value)
            if not encoded:
                continue
            # Prefer an explicit date over a year fallback mapping to the same key.
            if target_key not in params:
                params[target_key] = encoded
    return params


RESEARCH_PRODUCTS_V3_PARAMS: dict[str, str] = {
    "id": "id",
    "originalId": "originalId",
    "original_id": "originalId",
    "pids.value": "pid",
    "pids_value": "pid",
    "type": "type",
    "instances.type": "instanceType",
    "instances_type": "instanceType",
    "subjects.subject.value": "subjects",
    "subjects_subject_value": "subjects",
    "sdg": "sdg",
    "fos": "fos",
    "fromPublicationDate": "fromPublicationDate",
    "from_publication_date": "fromPublicationDate",
    "toPublicationDate": "toPublicationDate",
    "to_publication_date": "toPublicationDate",
    "fromPublicationYear": "fromPublicationDate",
    "from_publication_year": "fromPublicationDate",
    "toPublicationYear": "toPublicationDate",
    "to_publication_year": "toPublicationDate",
    "dateOfCollection": "dateOfCollection",
    "date_of_collection": "dateOfCollection",
    "mainTitle": "mainTitle",
    "main_title": "mainTitle",
    "descriptions": "description",
    "default": "search",
    "default_search": "search",
    "authors.fullName": "authorFullName",
    "authors_full_name": "authorFullName",
    "authors.pid.id.orcid": "authorOrcid",
    "authors_pid_id_orcid": "authorOrcid",
    "countries.code": "countryCode",
    "countries_code": "countryCode",
    "countryContinent": "countryContinent",
    "country_continent": "countryContinent",
    "isGlobalSouth": "isGlobalSouth",
    "is_global_south": "isGlobalSouth",
    "hasDoi": "hasDoi",
    "has_doi": "hasDoi",
    "hasPmid": "hasPmid",
    "has_pmid": "hasPmid",
    "hasPmcid": "hasPmcid",
    "has_pmcid": "hasPmcid",
    "hasArxiv": "hasArxiv",
    "has_arxiv": "hasArxiv",
    "hasHandle": "hasHandle",
    "has_handle": "hasHandle",
    "hasOrcid": "hasOrcid",
    "has_orcid": "hasOrcid",
    "hasAbstract": "hasAbstract",
    "has_abstract": "hasAbstract",
    "hasGrant": "hasGrant",
    "has_grant": "hasGrant",
    "hasLicence": "hasLicence",
    "has_licence": "hasLicence",
    "accessRight": "bestOpenAccessRightLabel",
    "access_right": "bestOpenAccessRightLabel",
    "accessRightId": "bestOpenAccessRightLabel",
    "access_right_id": "bestOpenAccessRightLabel",
    "openAccessColor": "openAccessColor",
    "open_access_color": "openAccessColor",
    "isGreen": "isGreen",
    "is_green": "isGreen",
    "isPeerReviewed": "isPeerReviewed",
    "is_peer_reviewed": "isPeerReviewed",
    "isInDiamondJournal": "isInDiamondJournal",
    "is_in_diamond_journal": "isInDiamondJournal",
    "isPubliclyFunded": "publiclyFunded",
    "is_publicly_funded": "publiclyFunded",
    "indicators.citationImpact.influenceClass": "influenceClass",
    "indicators_citation_impact_influence_class": "influenceClass",
    "indicators.citationImpact.popularityClass": "popularityClass",
    "indicators_citation_impact_popularity_class": "popularityClass",
    "indicators.citationImpact.impulseClass": "impulseClass",
    "indicators_citation_impact_impulse_class": "impulseClass",
    "indicators.citationImpact.citationClass": "citationCountClass",
    "indicators_citation_impact_citation_class": "citationCountClass",
    "indicators.citationImpact.citationCount": "citationCount",
    "indicators_citation_impact_citation_count": "citationCount",
    "publisher": "publisher",
    "instances.hostedBy.key": "relHostingDataSourceId",
    "instances_hosted_by_key": "relHostingDataSourceId",
    "collectedFrom.key": "relCollectedFromDatasourceId",
    "collected_from_key": "relCollectedFromDatasourceId",
    "projects.id": "relProjectId",
    "projects_id": "relProjectId",
    "projects.code": "relProjectCode",
    "projects_code": "relProjectCode",
    "links.funding.funder.shortname": "relFunders",
    "links_funding_funder_shortname": "relFunders",
    "fundingStreamId": "relFundingStreamId",
    "funding_stream_id": "relFundingStreamId",
    "organizations.id": "relOrganizationId",
    "organizations_id": "relOrganizationId",
    "rorId": "rorId",
    "ror_id": "rorId",
    "communities.code": "relCommunityId",
    "communities_code": "relCommunityId",
    "language": "language",
    "languageId": "language",
    "language_id": "language",
}

PROJECTS_V3_PARAMS: dict[str, str] = {
    "id": "id",
    "code": "code",
    "acronym": "acronym",
    "pid": "pid",
    "callIdentifier": "callIdentifier",
    "call_identifier": "callIdentifier",
    "projectStatus": "projectStatus",
    "project_status": "projectStatus",
    "title": "title",
    "keywords": "keywords",
    "default": "search",
    "default_search": "search",
    "funder": "funder",
    "funding.funder.shortname": "funderShortName",
    "funding_funder_shortname": "funderShortName",
    "fundingStreamId": "fundingStreamId",
    "funding_stream_id": "fundingStreamId",
    "funding.level0.id": "fundingLevel0Id",
    "funding_level0_id": "fundingLevel0Id",
    "funding.level1.id": "fundingLevel1Id",
    "funding_level1_id": "fundingLevel1Id",
    "funding.level2.id": "fundingLevel2Id",
    "funding_level2_id": "fundingLevel2Id",
    "country": "country",
    "countryContinent": "countryContinent",
    "country_continent": "countryContinent",
    "isGlobalSouth": "isGlobalSouth",
    "is_global_south": "isGlobalSouth",
    "openAccessMandateForPublications": "openAccessMandateForPublications",
    "open_access_mandate_for_publications": "openAccessMandateForPublications",
    "fromStartDate": "fromStartDate",
    "from_start_date": "fromStartDate",
    "toStartDate": "toStartDate",
    "to_start_date": "toStartDate",
    "fromEndDate": "fromEndDate",
    "from_end_date": "fromEndDate",
    "toEndDate": "toEndDate",
    "to_end_date": "toEndDate",
    "startYear": "startYear",
    "start_year": "startYear",
    "endYear": "endYear",
    "end_year": "endYear",
    "activeYear": "activeYear",
    "active_year": "activeYear",
    "organizationId": "relOrganizationId",
    "organization_id": "relOrganizationId",
    "organizationName": "relOrganizationName",
    "organization_name": "relOrganizationName",
    "organizationCountry": "relOrganizationCountryCode",
    "organization_country": "relOrganizationCountryCode",
    "communityId": "relCommunityId",
    "community_id": "relCommunityId",
    "collectedFromId": "relCollectedFromDatasourceId",
    "collected_from_id": "relCollectedFromDatasourceId",
}

ORGANIZATIONS_V3_PARAMS: dict[str, str] = {
    "id": "id",
    "pids.value": "pid",
    "pids_value": "pid",
    "legalName": "legalName",
    "legal_name": "legalName",
    "legalShortName": "legalShortName",
    "legal_short_name": "legalShortName",
    "default": "search",
    "default_search": "search",
    "countryCode": "countryCode",
    "country_code": "countryCode",
    "countryContinent": "countryContinent",
    "country_continent": "countryContinent",
    "isGlobalSouth": "isGlobalSouth",
    "is_global_south": "isGlobalSouth",
    "communityId": "relCommunityId",
    "community_id": "relCommunityId",
    "collectedFrom.key": "relCollectedFromDatasourceId",
    "collected_from_key": "relCollectedFromDatasourceId",
}

DATA_SOURCES_V3_PARAMS: dict[str, str] = {
    "id": "id",
    "pids.value": "pid",
    "pids_value": "pid",
    "officialName": "officialName",
    "official_name": "officialName",
    "englishName": "englishName",
    "english_name": "englishName",
    "default": "search",
    "default_search": "search",
    "type": "type",
    "subjects": "subjects",
    "contentTypes": "contentTypes",
    "content_types": "contentTypes",
    "eoscdatasourcetype.label": "eoscDatasourceType",
    "eoscdatasourcetype_label": "eoscDatasourceType",
    "jurisdiction.label": "jurisdiction",
    "jurisdiction_label": "jurisdiction",
    "thematic": "thematic",
    "languages": "languages",
    "country": "country",
    "countryContinent": "countryContinent",
    "country_continent": "countryContinent",
    "isGlobalSouth": "isGlobalSouth",
    "is_global_south": "isGlobalSouth",
    "compatibilityId": "compatibilityId",
    "compatibility_id": "compatibilityId",
    "compatibilityName": "compatibilityName",
    "compatibility_name": "compatibilityName",
    "organizationId": "relOrganizationId",
    "organization_id": "relOrganizationId",
    "communityId": "relCommunityId",
    "community_id": "relCommunityId",
    "collectedFrom.key": "relCollectedFromDatasourceId",
    "collected_from_key": "relCollectedFromDatasourceId",
    "collectedFrom.value": "collectedFromName",
    "collected_from_value": "collectedFromName",
}

PERSONS_V3_PARAMS: dict[str, str] = {
    "id": "id",
    "originalId": "originalId",
    "original_id": "originalId",
    "givenName": "givenName",
    "given_name": "givenName",
    "lastName": "lastName",
    "last_name": "lastName",
    "default": "search",
    "default_search": "search",
}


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
    original_id: StrFilter | None = Field(default=None, alias="originalId")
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
    access_right: StrFilter | None = Field(default=None, alias="accessRight")
    access_right_id: StrFilter | None = Field(default=None, alias="accessRightId")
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
    ror_id: StrFilter | None = Field(default=None, alias="rorId")
    communities_code: StrFilter | None = Field(default=None, alias="communities.code")
    language: StrFilter | None = None
    language_id: StrFilter | None = Field(default=None, alias="languageId")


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
    pids_value: StrFilter | None = Field(default=None, alias="pids.value")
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
    pids_value: StrFilter | None = Field(default=None, alias="pids.value")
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
    each attribute maps to one query parameter. Keys validate strictly: a
    name the route does not know raises a pydantic error (plain dicts are
    coerced through the model, so both spellings of a known key work and an
    unknown key fails fast instead of traveling as an ignored parameter).
    """

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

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
