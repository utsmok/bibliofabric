"""Pydantic models for the OA Forward Registry of Open Publishing Agreements."""

from pydantic import BaseModel, ConfigDict, Field


class OaForwardAgreement(BaseModel):
    """One agreement row from the OA Forward Registry CSV."""

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    publisher: str = Field(default="", alias="Publisher")
    country_territory: str = Field(default="", alias="Country / Territory")
    consortium_institution: str = Field(default="", alias="Consortium / Institution")
    start_date: str = Field(default="", alias="Start date")
    end_date: str = Field(default="", alias="End date")
    labeling: str = Field(default="", alias="Labeling")
    publicly_available: str = Field(default="", alias="Publicly available?")
    agreement_id: str = Field(default="", alias="Agreement ID")
    link: str = Field(default="", alias="Link to agreement page")


class OaForwardRegistry(BaseModel):
    """Fetched registry snapshot: URL, exact raw CSV bytes, and validated rows."""

    url: str
    content: bytes
    rows: list[OaForwardAgreement]


__all__ = ["OaForwardAgreement", "OaForwardRegistry"]
