"""Pydantic models for NIH RePORTER records.

Field names match the wire keys of the live API, which are snake_case for
projects. Publication records carry the camelCase wire keys ``coreproject``,
``pmid``, and ``applid``; their models give those snake_case names with
aliases. All models allow extra fields and keep every field optional, so a
record that omits an attribute still validates.
"""

from datetime import datetime

from pydantic import AliasChoices, BaseModel, ConfigDict, Field

from bibliofabric import SafeList, SafeStr

from .filters import ProjectNumSplit

_ModelConfig = ConfigDict(extra="allow", populate_by_name=True)


class Organization(BaseModel):
    """The funded organization of a project.

    ``org_duns`` and ``org_ueis`` are the historical DUNS and UEI lists;
    ``primary_duns`` and ``primary_uei`` the current values.
    """

    model_config = _ModelConfig

    org_name: SafeStr | None = None
    org_city: SafeStr | None = None
    org_state: SafeStr | None = None
    org_state_name: SafeStr | None = None
    org_country: SafeStr | None = None
    org_zipcode: SafeStr | None = None
    dept_type: SafeStr | None = None
    fips_country_code: SafeStr | None = None
    org_duns: SafeList[SafeStr] = []
    org_ueis: SafeList[SafeStr] = []
    primary_duns: SafeStr | None = None
    primary_uei: SafeStr | None = None
    org_fips: SafeStr | None = None
    org_ipf_code: SafeStr | None = None
    external_org_id: int | None = None


class PrincipalInvestigator(BaseModel):
    """One principal investigator of a project."""

    model_config = _ModelConfig

    profile_id: int | None = None
    first_name: SafeStr | None = None
    middle_name: SafeStr | None = None
    last_name: SafeStr | None = None
    full_name: SafeStr | None = None
    title: SafeStr | None = None
    is_contact_pi: bool | None = None


class ProgramOfficer(BaseModel):
    """One program officer of a project."""

    model_config = _ModelConfig

    first_name: SafeStr | None = None
    middle_name: SafeStr | None = None
    last_name: SafeStr | None = None
    full_name: SafeStr | None = None
    title: SafeStr | None = None


class AgencyIc(BaseModel):
    """One NIH institute or center, as admin agency or funding source."""

    model_config = _ModelConfig

    code: SafeStr | None = None
    name: SafeStr | None = None
    abbreviation: SafeStr | None = None


class AgencyIcAdmin(AgencyIc):
    """The admin institute or center of a project."""

    model_config = _ModelConfig

    admin_org_id: SafeStr | None = None
    admin_funding_url: SafeStr | None = None


class AgencyIcFunding(AgencyIc):
    """One institute or center that funds the project in one fiscal year."""

    model_config = _ModelConfig

    fy: int | None = None
    total_cost: float | None = None
    direct_cost_ic: float | None = None
    indirect_cost_ic: float | None = None


class OrganizationType(BaseModel):
    """The organization type of a project (school of medicine, and so on)."""

    model_config = _ModelConfig

    name: SafeStr | None = None
    code: SafeStr | None = None
    is_other: bool | None = None


class GeoLocation(BaseModel):
    """The geographic coordinates of the funded organization."""

    model_config = _ModelConfig

    lon: float | None = None
    lat: float | None = None


class FullStudySection(BaseModel):
    """The study section that reviewed the application."""

    model_config = _ModelConfig

    srg_code: SafeStr | None = None
    srg_flex: SafeStr | None = None
    sra_designator_code: SafeStr | None = None
    sra_flex_code: SafeStr | None = None
    group_code: SafeStr | None = None
    name: SafeStr | None = None


class Project(BaseModel):
    """One NIH RePORTER project record.

    Dates arrive as ``YYYY-MM-DDTHH:MM:SS`` strings and validate into
    ``datetime``. ``arra_funded`` arrives as ``Y``/``N`` and validates into
    ``bool``. ``terms`` and ``pref_terms`` are ``<...>`` or
    semicolon-joined term strings; ``spending_categories_desc`` repeats the
    descriptions of the ``spending_categories`` identifiers.
    """

    model_config = _ModelConfig

    appl_id: int | None = None
    subproject_id: int | None = None
    fiscal_year: int | None = None
    project_num: SafeStr | None = None
    project_serial_num: SafeStr | None = None
    core_project_num: SafeStr | None = None
    project_title: SafeStr | None = None
    abstract_text: SafeStr | None = None
    phr_text: SafeStr | None = None
    terms: SafeStr | None = None
    pref_terms: SafeStr | None = None
    project_start_date: datetime | None = None
    project_end_date: datetime | None = None
    budget_start: datetime | None = None
    budget_end: datetime | None = None
    award_notice_date: datetime | None = None
    date_added: datetime | None = None
    award_amount: int | None = None
    direct_cost_amt: int | None = None
    indirect_cost_amt: int | None = None
    is_active: bool | None = None
    is_new: bool | None = None
    arra_funded: bool | None = None
    multiyear_award_flag: bool | None = None
    award_type: SafeStr | None = None
    activity_code: SafeStr | None = None
    funding_mechanism: SafeStr | None = None
    mechanism_code_dc: SafeStr | None = None
    agency_code: SafeStr | None = None
    covid_response: SafeList[SafeStr] = []
    cfda_code: SafeStr | None = None
    cong_dist: SafeStr | None = None
    opportunity_number: SafeStr | None = None
    project_detail_url: SafeStr | None = None
    contact_pi_name: SafeStr | None = None
    spending_categories: SafeList[int] = []
    spending_categories_desc: SafeStr | None = None
    organization: Organization | None = None
    organization_type: OrganizationType | None = None
    geo_lat_lon: GeoLocation | None = None
    full_study_section: FullStudySection | None = None
    project_num_split: ProjectNumSplit | None = None
    agency_ic_admin: AgencyIcAdmin | None = None
    agency_ic_fundings: SafeList[AgencyIcFunding] = []
    principal_investigators: SafeList[PrincipalInvestigator] = []
    program_officers: SafeList[ProgramOfficer] = []

    @property
    def contact_pi(self) -> PrincipalInvestigator | None:
        """Return the contact principal investigator, if the record names one."""
        for pi in self.principal_investigators:
            if pi.is_contact_pi:
                return pi
        return None


class Publication(BaseModel):
    """One NIH RePORTER publication record.

    The route serves three fields: the core project number, the PubMed id,
    and the latest application id linked to the publication.
    """

    model_config = _ModelConfig

    core_project_num: SafeStr | None = Field(
        None, validation_alias=AliasChoices("core_project_num", "coreproject")
    )
    pmid: int | None = None
    appl_id: int | None = Field(
        None, validation_alias=AliasChoices("appl_id", "applid")
    )


__all__ = [
    "AgencyIc",
    "AgencyIcAdmin",
    "AgencyIcFunding",
    "FullStudySection",
    "GeoLocation",
    "Organization",
    "OrganizationType",
    "PrincipalInvestigator",
    "ProgramOfficer",
    "Project",
    "Publication",
]
