"""Pydantic models for the NSF Award Search client.

The v1 award records use camelCase wire names (including the upstream
typo ``piMiddeInitial``); the v2 lookup records and the export records use
their own mixed shapes. Every field is optional and unknown fields are
kept, because the API adds fields without notice.
"""

from datetime import date, datetime
from typing import Any

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    RootModel,
    field_validator,
)

from bibliofabric.types import SafeList

_MMDDYYYY = "%m/%d/%Y"


def _parse_mmddyyyy(value: Any) -> Any:
    """Parse ``mm/dd/yyyy`` date strings; empty strings become ``None``."""
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            return datetime.strptime(text, _MMDDYYYY).date()
        except ValueError:
            pass
    return value


class ServiceNotification(BaseModel):
    """One entry of the ``serviceNotification`` error list."""

    model_config = ConfigDict(extra="allow")

    code: str | None = Field(None, alias="notificationCode")
    message: str | None = Field(None, alias="notificationMessage")
    notification_type: str | None = Field(None, alias="notificationType")


class JournalArticle(BaseModel):
    """One publication linked to an award through the ``jrnl`` field."""

    model_config = ConfigDict(extra="allow")

    article_title: str | None = Field(None, alias="artTitl")
    authors: SafeList[str] = Field(default_factory=list, alias="auth")
    author_identifier_code: str | None = Field(None, alias="authIndCode")
    digital_object_id: str | None = Field(None, alias="dgtlObjId")
    journal_title: str | None = Field(None, alias="jrnlTitl")
    journal_volume: str | None = Field(None, alias="jrnlVol")
    journal_year: str | None = Field(None, alias="jrnlYr")
    first_page_number: str | None = Field(None, alias="artPageNum")
    last_page_number: str | None = Field(None, alias="endPageNum")
    parent_publication_id: str | None = Field(None, alias="parPblcId")
    source_uri: str | None = Field(None, alias="srceUri")


class Award(BaseModel):
    """One NSF award record of the v1 API.

    Amount fields arrive as strings or integers; the Y/N flags arrive as
    strings or booleans. The person lists arrive as lists, and a scalar
    string becomes a one-element list. Dates use ``mm/dd/yyyy``.
    """

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    id: str | None = None
    title: str | None = None
    agency: str | None = None
    abstract_text: str | None = Field(None, alias="abstractText")
    active_awd: bool | None = Field(None, alias="activeAwd")
    hist_awd: bool | None = Field(None, alias="histAwd")

    award_agency_code: str | None = Field(None, alias="awardAgencyCode")
    awardee: str | None = None
    awardee_address: str | None = Field(None, alias="awardeeAddress")
    awardee_city: str | None = Field(None, alias="awardeeCity")
    awardee_country_code: str | None = Field(None, alias="awardeeCountryCode")
    awardee_district: str | None = Field(None, alias="awardeeDistrict")
    awardee_district_code: str | None = Field(None, alias="awardeeDistrictCode")
    awardee_name: str | None = Field(None, alias="awardeeName")
    awardee_phone: str | None = Field(None, alias="awardeePhone")
    awardee_state_code: str | None = Field(None, alias="awardeeStateCode")
    awardee_zip_code: str | None = Field(None, alias="awardeeZipCode")
    cfda_number: str | None = Field(None, alias="cfdaNumber")
    co_pd_pi: SafeList[str] = Field(default_factory=list, alias="coPDPI")

    amendment_date: date | None = Field(None, alias="date")
    start_date: date | None = Field(None, alias="startDate")
    exp_date: date | None = Field(None, alias="expDate")
    init_amendment_date: date | None = Field(None, alias="initAmendmentDate")
    latest_amendment_date: date | None = Field(None, alias="latestAmendmentDate")

    estimated_total_amt: int | None = Field(None, alias="estimatedTotalAmt")
    funds_obligated_amt: int | None = Field(None, alias="fundsObligatedAmt")
    funds_obligated: SafeList[str] = Field(default_factory=list, alias="fundsObligated")
    fund_agency_code: str | None = Field(None, alias="fundAgencyCode")
    fund_program_name: str | None = Field(None, alias="fundProgramName")

    dir_abbr: str | None = Field(None, alias="dirAbbr")
    div_abbr: str | None = Field(None, alias="divAbbr")
    org_code_dir: str | None = Field(None, alias="orgCodeDir")
    org_code_div: str | None = Field(None, alias="orgCodeDiv")
    org_long_name: str | None = Field(None, alias="orgLongName")
    org_long_name2: str | None = Field(None, alias="orgLongName2")
    org_url: str | None = Field(None, alias="orgUrl")
    parent_uei_number: str | None = Field(None, alias="parentUeiNumber")
    uei_number: str | None = Field(None, alias="ueiNumber")
    managing_pec: str | None = Field(None, alias="managingPec")
    prog_ele_code: str | None = Field(None, alias="progEleCode")
    prog_ref_code: str | None = Field(None, alias="progRefCode")
    program: str | None = None
    primary_program: SafeList[str] = Field(default_factory=list, alias="primaryProgram")
    jrnl: SafeList[JournalArticle] = Field(default_factory=list)
    trans_type: str | None = Field(None, alias="transType")
    public_access_mandate: str | None = Field(None, alias="publicAccessMandate")
    project_outcomes_report: str | None = Field(None, alias="projectOutComesReport")

    pd_pi_name: str | None = Field(None, alias="pdPIName")
    pi: SafeList[str] = Field(default_factory=list)
    pi_email: str | None = Field(None, alias="piEmail")
    pi_first_name: str | None = Field(None, alias="piFirstName")
    pi_last_name: str | None = Field(None, alias="piLastName")
    # The API spells the middle-initial field ``piMiddeInitial``.
    pi_middle_initial: str | None = Field(None, alias="piMiddeInitial")
    po_email: str | None = Field(None, alias="poEmail")
    po_name: str | None = Field(None, alias="poName")
    po_phone: str | None = Field(None, alias="poPhone")

    perf_address: str | None = Field(None, alias="perfAddress")
    perf_city: str | None = Field(None, alias="perfCity")
    perf_country_code: str | None = Field(None, alias="perfCountryCode")
    perf_district: str | None = Field(None, alias="perfDistrict")
    perf_district_code: str | None = Field(None, alias="perfDistrictCode")
    perf_location: str | None = Field(None, alias="perfLocation")
    perf_state_code: str | None = Field(None, alias="perfStateCode")
    perf_zip_code: str | None = Field(None, alias="perfZipCode")

    @field_validator(
        "amendment_date",
        "start_date",
        "exp_date",
        "init_amendment_date",
        "latest_amendment_date",
        mode="before",
    )
    @classmethod
    def _parse_dates(cls, value: Any) -> Any:
        """Read ``mm/dd/yyyy`` strings; empty strings become ``None``."""
        return _parse_mmddyyyy(value)

    @field_validator("active_awd", "hist_awd", mode="before")
    @classmethod
    def _parse_flag(cls, value: Any) -> Any:
        """Read ``"true"``/``"false"`` strings as booleans."""
        if isinstance(value, str):
            text = value.strip().lower()
            if text in ("true", "y", "1"):
                return True
            if text in ("false", "n", "0", ""):
                return False
        return value

    @field_validator("estimated_total_amt", "funds_obligated_amt", mode="before")
    @classmethod
    def _parse_amount(cls, value: Any) -> Any:
        """Read amount strings; empty strings become ``None``."""
        if isinstance(value, str):
            text = value.strip()
            return int(text) if text else None
        return value


class _LookupRecord(BaseModel):
    """Common shape of the v2 lookup records."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    timestamp: str | None = Field(None, alias="@timestamp")
    id: str | None = None
    version: str | None = None


class PrincipalInvestigator(_LookupRecord):
    """One person record of the ``piLookup`` route."""

    country_code: str | None = Field(None, alias="ctryCode")
    city_name: str | None = Field(None, alias="ctyName")
    institution_id: str | None = Field(None, alias="instId")
    department_name: str | None = Field(None, alias="piDeptName")
    email_address: str | None = Field(None, alias="piEmaiAddr")
    first_name: str | None = Field(None, alias="piFrstName")
    last_name: str | None = Field(None, alias="piLastName")
    middle_initial: str | None = Field(None, alias="piMidInit")
    state_code: str | None = Field(None, alias="stCode")
    zip_code: str | None = Field(None, alias="zipCode")


class Institution(_LookupRecord):
    """One organization record of the ``institutionsLookup`` route."""

    congressional_district_code: str | None = Field(None, alias="congDistCode")
    country_code: str | None = Field(None, alias="ctryCode")
    city_same_as_institution: str | None = Field(None, alias="ctySame")
    name: str | None = Field(None, alias="instName")
    phone_number: str | None = Field(None, alias="instPhonNum")
    short_name: str | None = Field(None, alias="instShrtName")
    state_code: str | None = Field(None, alias="stCode")
    street_address: str | None = Field(None, alias="strAddr")
    zip_code: str | None = Field(None, alias="zipCode")


class Program(_LookupRecord):
    """One program record of the ``programsLookup`` route."""

    code: str | None = Field(None, alias="code")
    long_name: str | None = Field(None, alias="longName")
    name: str | None = Field(None, alias="name")
    program_type: str | None = Field(None, alias="type")


class ProgramElement(_LookupRecord):
    """One program element record of the ``pgmElesLookup`` route."""

    element_id: str | None = Field(None, alias="id")
    long_name: str | None = Field(None, alias="pgmEleLongName")
    name: str | None = Field(None, alias="pgmEleName")
    reimbursement_flag: str | None = Field(None, alias="reimNonReimFlag")


class ProgramReference(BaseModel):
    """One program reference record of the ``pgmRefsLookup`` route.

    Live queries returned an empty list for every tested input, so only
    the ``code`` key the web UI reads is typed; the rest stays in ``extra``.
    """

    model_config = ConfigDict(extra="allow")

    code: str | None = None


class CodeNameMap(RootModel[dict[str, str]]):
    """A code-to-name map: organizations, states, countries, instruments."""

    root: dict[str, str]


class CongressionalDistricts(RootModel[list[str]]):
    """The congressional district codes of one state."""

    root: list[str]


class RefineBucket(BaseModel):
    """One facet bucket of a ``refine`` answer."""

    model_config = ConfigDict(extra="allow")

    key: str | None = None
    doc_count: int | None = Field(None, alias="docCount")


class RefineResponse(RootModel[dict[str, list[RefineBucket]]]):
    """The facet buckets of a ``refine`` answer, keyed by filter field."""

    root: dict[str, list[RefineBucket]]


class ExportFile(BaseModel):
    """One entry of the award export listing."""

    model_config = ConfigDict(extra="allow")

    file_name: str | None = Field(None, alias="fileName")
    storage_class: str | None = Field(None, alias="storageClass")
    size: int | None = None
    download_url: str | None = Field(None, alias="downloadUrl")
    last_modified: str | None = Field(None, alias="lastModified")


class S3FileList(BaseModel):
    """The award export listing of the ``s3/list-files`` route."""

    model_config = ConfigDict(extra="allow")

    is_truncated: bool | None = Field(None, alias="isTruncated")
    bucket_name: str | None = Field(None, alias="bucketName")
    base_url: str | None = Field(None, alias="baseUrl")
    usage: str | None = None
    files: SafeList[ExportFile] = Field(default_factory=list)
    region: str | None = None
    total_files: int | None = Field(None, alias="totalFiles")
    message: str | None = None


class ExportPrincipalInvestigator(BaseModel):
    """One principal investigator of an export record."""

    model_config = ConfigDict(extra="allow")

    pi_role: str | None = None
    pi_first_name: str | None = None
    pi_last_name: str | None = None
    pi_mid_init: str | None = None
    pi_sufx_name: str | None = None
    pi_full_name: str | None = None
    pi_email_addr: str | None = None
    nsf_id: str | None = None
    pi_start_date: date | None = None
    pi_end_date: date | None = None


class ExportInstitution(BaseModel):
    """The awardee institution of an export record."""

    model_config = ConfigDict(extra="allow")

    inst_name: str | None = None
    inst_street_address: str | None = None
    inst_street_address_2: str | None = None
    inst_city_name: str | None = None
    inst_state_code: str | None = None
    inst_state_name: str | None = None
    inst_phone_num: str | None = None
    inst_zip_code: str | None = None
    inst_country_name: str | None = None
    cong_dist_code: str | None = None
    st_cong_dist_code: str | None = None
    org_lgl_bus_name: str | None = None
    org_prnt_uei_num: str | None = None
    org_uei_num: str | None = None


class ExportPerformanceSite(BaseModel):
    """The performance site of an export record."""

    model_config = ConfigDict(extra="allow")

    perf_inst_name: str | None = None
    perf_str_addr: str | None = None
    perf_city_name: str | None = None
    perf_st_code: str | None = None
    perf_st_name: str | None = None
    perf_zip_code: str | None = None
    perf_ctry_code: str | None = None
    perf_cong_dist: str | None = None
    perf_st_cong_dist: str | None = None
    perf_ctry_name: str | None = None
    perf_ctry_flag: str | None = None


class ExportProgramElement(BaseModel):
    """One program element of an export record."""

    model_config = ConfigDict(extra="allow")

    pgm_ele_code: str | None = None
    pgm_ele_name: str | None = None


class ExportFund(BaseModel):
    """One funding source of an export record."""

    model_config = ConfigDict(extra="allow")

    app_code: str | None = None
    app_name: str | None = None
    app_symb_id: str | None = None
    fund_code: str | None = None
    fund_name: str | None = None
    fund_symb_id: str | None = None


class ExportObligation(BaseModel):
    """One fiscal-year obligation of an export record."""

    model_config = ConfigDict(extra="allow")

    fund_oblg_fiscal_yr: int | None = None
    fund_oblg_amt: float | None = None


class ExportAward(BaseModel):
    """One award of a downloaded export file.

    The export format differs from the v1 API records: snake_case keys,
    ISO dates, and nested objects for the institution, the performance
    site, the investigators, and the funding sources. ``pgm_ref`` stays a
    raw dict list because its non-null record shape is unverified.
    """

    model_config = ConfigDict(extra="allow")

    awd_id: str | None = None
    agcy_id: str | None = None
    tran_type: str | None = None
    awd_istr_txt: str | None = None
    awd_titl_txt: str | None = None
    cfda_num: str | None = None
    org_code: str | None = None
    po_phone: str | None = None
    po_email: str | None = None
    po_sign_block_name: str | None = None
    awd_eff_date: date | None = None
    awd_exp_date: date | None = None
    awd_min_amd_letter_date: date | None = None
    awd_max_amd_letter_date: date | None = None
    tot_intn_awd_amt: float | None = None
    awd_amount: float | None = None
    awd_arra_amount: float | None = None
    awd_abstract_narration: str | None = None
    dir_abbr: str | None = None
    org_dir_long_name: str | None = None
    div_abbr: str | None = None
    org_div_long_name: str | None = None
    awd_agcy_code: str | None = None
    fund_agcy_code: str | None = None
    oblg_fy: SafeList[ExportObligation] = Field(default_factory=list)
    pi: SafeList[ExportPrincipalInvestigator] = Field(default_factory=list)
    inst: ExportInstitution | None = None
    perf_inst: ExportPerformanceSite | None = None
    pgm_ele: SafeList[ExportProgramElement] = Field(default_factory=list)
    pgm_ref: list[dict[str, Any]] | None = None
    app_fund: SafeList[ExportFund] = Field(default_factory=list)
    por: str | None = None


__all__ = [
    "Award",
    "CodeNameMap",
    "CongressionalDistricts",
    "ExportAward",
    "ExportFile",
    "ExportFund",
    "ExportInstitution",
    "ExportObligation",
    "ExportPerformanceSite",
    "ExportPrincipalInvestigator",
    "ExportProgramElement",
    "Institution",
    "JournalArticle",
    "PrincipalInvestigator",
    "Program",
    "ProgramElement",
    "ProgramReference",
    "RefineBucket",
    "RefineResponse",
    "S3FileList",
    "ServiceNotification",
]
