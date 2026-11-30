"""Pydantic filter models for the NIH RePORTER v2 search payloads.

Field names match the ``criteria`` keys of the live API exactly, so no
aliases are needed. The API silently ignores unknown criteria keys (a
misspelled filter changes nothing instead of failing), so prefer the typed
fields. Values travel as JSON arrays and nested objects, never as joined
strings. Every model allows extra fields, so criteria added upstream stay
usable before they land here.
"""

from collections.abc import Sequence

from pydantic import BaseModel, ConfigDict

_SharedConfig = ConfigDict(extra="allow", populate_by_name=True)


class NameCriteria(BaseModel):
    """One person-name criterion of ``pi_names`` and ``po_names``.

    ``any_name``, ``first_name``, and ``last_name`` match with wildcards, so
    partial names are accepted; ``middle_name`` matches exactly.
    """

    model_config = _SharedConfig

    any_name: str | None = None
    first_name: str | None = None
    middle_name: str | None = None
    last_name: str | None = None


class DateRange(BaseModel):
    """A from/to date range (``project_start_date``, ``date_added``, ...).

    Both values take ``YYYY-MM-DD``. Leave a side ``None`` (it is omitted)
    to make the range open on that side.
    """

    model_config = _SharedConfig

    from_date: str | None = None
    to_date: str | None = None


class AmountRange(BaseModel):
    """An award amount range for ``award_amount_range``."""

    model_config = _SharedConfig

    has_value: bool | None = None
    min_amount: float | None = None
    max_amount: float | None = None


class ProjectNumSplit(BaseModel):
    """A split project number for ``project_num_split``.

    Every part is a string and every part is optional; the parts together
    assemble one grant number (application type, activity code, institute
    code, serial number, support year, and suffix).
    """

    model_config = _SharedConfig

    appl_type_code: str | None = None
    activity_code: str | None = None
    ic_code: str | None = None
    serial_num: str | None = None
    support_year: str | None = None
    full_support_year: str | None = None
    suffix_code: str | None = None


class SpendingCategoriesCriteria(BaseModel):
    """NIH spending categories for ``spending_categories``.

    ``values`` takes the numeric RCRC category identifiers. With
    ``match_all=True`` the project must carry every category, with
    ``match_all=False`` at least one.
    """

    model_config = _SharedConfig

    values: Sequence[int] = []
    match_all: bool = False


class AdvancedTextSearch(BaseModel):
    """The ``advanced_text_search`` criterion.

    ``operator`` is ``and``, ``or``, or ``advanced``. ``search_field`` takes
    ``projecttitle``, ``abstracttext``, ``terms``, or ``all``; several fields
    are comma separated (``projecttitle,terms``). ``search_text`` is the
    text to find; quote phrases for exact matches.
    """

    model_config = _SharedConfig

    search_text: str | None = None
    operator: str | None = None
    search_field: str | None = None
    formatted_search_text: str | None = None


class StudySectionCriteria(BaseModel):
    """A study section for ``full_study_sections``.

    The API reads this criterion as objects, not as bare codes, and rejects
    a bare string with a 400. ``srg_code`` is the common key (``SBIA``).
    """

    model_config = _SharedConfig

    srg_code: str | None = None
    srg_flex: str | None = None
    sra_designator_code: str | None = None
    sra_flex_code: str | None = None
    group_code: str | None = None
    name: str | None = None


class ProjectFilters(BaseModel):
    """Filter model for the ``/v2/projects/search`` route.

    Array criteria read as ``OR`` inside one key (any of the values) and as
    ``AND`` across keys. ``fiscal_years=[]`` is the documented way to search
    all fiscal years. ``org_names`` matches with wildcards; pass
    ``org_names_exact_match`` for exact names. ``project_nums`` accepts
    ``*`` wildcards. ``award_types`` takes ``4C`` for competing type 4 and
    ``4N`` for noncompeting type 4.
    """

    model_config = _SharedConfig

    use_relevance: bool | None = None
    fiscal_years: Sequence[int] | None = None
    include_active_projects: bool | None = None
    pi_names: Sequence[NameCriteria] | None = None
    po_names: Sequence[NameCriteria] | None = None
    org_names: Sequence[str] | None = None
    org_names_exact_match: Sequence[str] | None = None
    pi_profile_ids: Sequence[int] | None = None
    org_cities: Sequence[str] | None = None
    org_states: Sequence[str] | None = None
    org_countries: Sequence[str] | None = None
    project_nums: Sequence[str] | None = None
    appl_ids: Sequence[int] | None = None
    project_num_split: ProjectNumSplit | None = None
    agencies: Sequence[str] | None = None
    is_agency_admin: bool | None = None
    is_agency_funding: bool | None = None
    activity_codes: Sequence[str] | None = None
    cooperative_agreement_codes: Sequence[str] | None = None
    award_types: Sequence[str] | None = None
    dept_types: Sequence[str] | None = None
    cong_dists: Sequence[str] | None = None
    foa: Sequence[str] | None = None
    opportunity_numbers: Sequence[str] | None = None
    spending_categories: SpendingCategoriesCriteria | None = None
    project_start_date: DateRange | None = None
    project_end_date: DateRange | None = None
    date_added: DateRange | None = None
    award_notice_date: DateRange | None = None
    organization_type: Sequence[str] | None = None
    full_study_sections: Sequence[StudySectionCriteria] | None = None
    award_amount_range: AmountRange | None = None
    exclude_subprojects: bool | None = None
    multi_year_award_flag: bool | None = None
    multi_pi_only: bool | None = None
    newly_added_projects_only: bool | None = None
    sub_project_only: bool | None = None
    funding_mechanism: Sequence[str] | None = None
    covid_response: Sequence[str] | None = None
    outcomes_only: bool | None = None
    arra_type: Sequence[str] | None = None
    advanced_text_search: AdvancedTextSearch | None = None


class PublicationFilters(BaseModel):
    """Filter model for the ``/v2/publications/search`` route.

    ``pmids`` takes PubMed ids, ``appl_ids`` application ids, and
    ``core_project_nums`` core project numbers; project numbers accept
    ``*`` wildcards. The route has no free-text criterion.
    """

    model_config = _SharedConfig

    pmids: Sequence[str] | None = None
    appl_ids: Sequence[int] | None = None
    core_project_nums: Sequence[str] | None = None


__all__ = [
    "AdvancedTextSearch",
    "AmountRange",
    "DateRange",
    "NameCriteria",
    "ProjectFilters",
    "StudySectionCriteria",
    "ProjectNumSplit",
    "PublicationFilters",
    "SpendingCategoriesCriteria",
]
