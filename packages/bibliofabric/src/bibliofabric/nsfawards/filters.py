"""Filter model for the NSF v1 award search route.

Field names follow the client conventions; the wire names of the API are
pydantic aliases, and ``serialize_filter_params`` dumps by alias. Date
filters serialize to the ``mm/dd/yyyy`` form the API accepts. District
codes and program sources accept several values, which serialize as the
comma-joined lists the API documents.
"""

from datetime import date

from pydantic import BaseModel, ConfigDict, Field, field_serializer

from bibliofabric.types import SafeList


def _mmddyyyy(value: date) -> str:
    """Serialize a date filter the way the API requires."""
    return value.strftime("%m/%d/%Y")


class AwardFilters(BaseModel):
    """Filters for ``AwardsResource.search()`` and ``iterate()``.

    Every field is optional; omitted fields leave the criterion out of the
    query. The API accepts one value per criterion except where a sequence
    is documented.
    """

    model_config = ConfigDict(populate_by_name=True)

    id: str | None = None
    agency: str | None = None
    active_awards: bool | None = Field(None, alias="ActiveAwards")
    expired_awards: bool | None = Field(None, alias="ExpiredAwards")
    awardee_city: str | None = Field(None, alias="awardeeCity")
    awardee_country_code: str | None = Field(None, alias="awardeeCountryCode")
    awardee_district_code: SafeList[str] | None = Field(
        None, alias="awardeeDistrictCode"
    )
    awardee_name: str | None = Field(None, alias="awardeeName")
    awardee_state_code: str | None = Field(None, alias="awardeeStateCode")
    awardee_zip_code: str | None = Field(None, alias="awardeeZipCode")
    cfda_number: str | None = Field(None, alias="cfdaNumber")
    co_pd_pi: str | None = Field(None, alias="coPDPI")
    fund_code: str | None = Field(None, alias="fundCode")
    fund_program_name: str | None = Field(None, alias="fundProgramName")
    hist_awd: bool | None = Field(None, alias="histAwd")
    parent_uei_number: str | None = Field(None, alias="parentUeiNumber")
    program_element_code: SafeList[str] | None = Field(None, alias="ProgEleCode")
    program_reference_code: SafeList[str] | None = Field(None, alias="ProgRefCode")
    pd_pi_name: str | None = Field(None, alias="pdPIName")
    primary_program: SafeList[str] | None = Field(None, alias="primaryProgram")
    po_name: str | None = Field(None, alias="poName")
    trans_type: str | None = Field(None, alias="transType")

    date_start: date | None = Field(None, alias="dateStart")
    date_end: date | None = Field(None, alias="dateEnd")
    start_date_start: date | None = Field(None, alias="startDateStart")
    start_date_end: date | None = Field(None, alias="startDateEnd")
    exp_date_start: date | None = Field(None, alias="expDateStart")
    exp_date_end: date | None = Field(None, alias="expDateEnd")

    estimated_total_amt_from: int | None = Field(None, alias="estimatedTotalAmtFrom")
    estimated_total_amt_to: int | None = Field(None, alias="estimatedTotalAmtTo")
    funds_obligated_amt_from: int | None = Field(None, alias="fundsObligatedAmtFrom")
    funds_obligated_amt_to: int | None = Field(None, alias="fundsObligatedAmtTo")

    perf_city: str | None = Field(None, alias="perfCity")
    perf_country_code: str | None = Field(None, alias="perfCountryCode")
    perf_district_code: SafeList[str] | None = Field(None, alias="perfDistrictCode")
    perf_location: str | None = Field(None, alias="perfLocation")
    perf_state_code: str | None = Field(None, alias="perfStateCode")
    perf_zip_code: str | None = Field(None, alias="perfZipCode")

    @field_serializer(
        "date_start",
        "date_end",
        "start_date_start",
        "start_date_end",
        "exp_date_start",
        "exp_date_end",
    )
    def _serialize_date(self, value: date | None) -> str | None:
        """Write date filters in the ``mm/dd/yyyy`` form the API accepts."""
        return None if value is None else _mmddyyyy(value)


__all__ = ["AwardFilters"]
