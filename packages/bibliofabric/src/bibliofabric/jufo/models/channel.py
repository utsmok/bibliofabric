"""Pydantic models for JUFO publication channel records."""

import re
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field


def _blank_to_none(value: object) -> object:
    """Map the empty string the API sends for missing data to ``None``."""
    if isinstance(value, str) and not value.strip():
        return None
    return value


EmptyNoneStr = Annotated[str | None, BeforeValidator(_blank_to_none)]
EmptyNoneInt = Annotated[int | None, BeforeValidator(_blank_to_none)]
EmptyNoneFloat = Annotated[float | None, BeforeValidator(_blank_to_none)]
EmptyNoneDate = Annotated[datetime | None, BeforeValidator(_blank_to_none)]
EmptyNoneBool = Annotated[bool | None, BeforeValidator(_blank_to_none)]

_HistoryPair = re.compile(r"(?P<year>20\d\d):(?P<level>\d+)")


class ChannelHit(BaseModel):
    """One row of a search answer: the stub the search route returns.

    Rows whose channel left the current database carry an empty
    ``Jufo_ID``; that maps to ``None`` and such rows cannot be fetched by
    id.
    """

    jufo_id: EmptyNoneStr = Field(None, alias="Jufo_ID")
    link: EmptyNoneStr = Field(None, alias="Link")
    name: str = Field(alias="Name")
    type: str = Field(alias="Type")

    model_config = ConfigDict(extra="allow", populate_by_name=True)


class Channel(BaseModel):
    """One publication channel of the JUFO database, by JUFO id.

    Every field the single-channel route sends is a JSON string; numeric
    fields validate into ``int`` or ``float`` and the empty string the API
    sends for missing data becomes ``None``. ``type`` reads ``Lehti/sarja``
    (journal or series), ``Kirjakustantaja`` (book publisher), or
    ``Konferenssi`` (conference); the database also serves the spelling
    ``Lehti/Sarja`` for a few records.
    """

    jufo_id: EmptyNoneStr = Field(None, alias="Jufo_ID")
    level: EmptyNoneInt = Field(None, alias="Level")
    name: str = Field(alias="Name")
    abbreviation: EmptyNoneStr = Field(None, alias="Abbreviation")
    other_title: EmptyNoneStr = Field(None, alias="Other_Title")
    title_details: EmptyNoneStr = Field(None, alias="Title_Details")
    issnl: EmptyNoneStr = Field(None, alias="ISSNL")
    issn_print: EmptyNoneStr = Field(None, alias="ISSN1")
    issn_online: EmptyNoneStr = Field(None, alias="ISSN2")
    isbn: EmptyNoneStr = Field(None, alias="ISBN")
    continues: EmptyNoneStr = Field(None, alias="Continues")
    continued_by: EmptyNoneStr = Field(None, alias="Continued_by")
    type: str = Field(alias="Type")
    website: EmptyNoneStr = Field(None, alias="Website")
    country: EmptyNoneStr = Field(None, alias="Country")
    publisher: EmptyNoneStr = Field(None, alias="Publisher")
    language: EmptyNoneStr = Field(None, alias="Language")
    year_start: EmptyNoneInt = Field(None, alias="Year_Start")
    year_end: EmptyNoneInt = Field(None, alias="Year_End")
    active: EmptyNoneStr = Field(None, alias="Active")
    norway_level: EmptyNoneInt = Field(None, alias="Norway_Level")
    denmark_level: EmptyNoneInt = Field(None, alias="Denmark_Level")
    sjr: EmptyNoneFloat = Field(None, alias="SJR_SJR")
    snip: EmptyNoneFloat = Field(None, alias="SNIP")
    ipp: EmptyNoneFloat = Field(None, alias="IPP")
    doaj_index: EmptyNoneInt = Field(None, alias="DOAJ_Index")
    jfi_index: EmptyNoneInt = Field(None, alias="Jfi_Index")
    bielefeld_index: EmptyNoneInt = Field(None, alias="Bfeld_Index")
    virta_gold: EmptyNoneInt = Field(None, alias="Virta_Gold")
    virta_hybrid: EmptyNoneInt = Field(None, alias="Virta_Hybrid")
    virta_green: EmptyNoneInt = Field(None, alias="Virta_Green")
    sherpa_romeo_code: EmptyNoneStr = Field(None, alias="Sherpa_Romeo_Code")
    created_at: EmptyNoneDate = Field(None, alias="CreatedAt")
    modified_at: EmptyNoneDate = Field(None, alias="ModifiedAt")
    active_binary: EmptyNoneInt = Field(None, alias="Active_Binary")
    jufo_2012: EmptyNoneInt = Field(None, alias="Jufo_2012")
    jufo_2013: EmptyNoneInt = Field(None, alias="Jufo_2013")
    jufo_2014: EmptyNoneInt = Field(None, alias="Jufo_2014")
    jufo_2015: EmptyNoneInt = Field(None, alias="Jufo_2015")
    jufo_2016: EmptyNoneInt = Field(None, alias="Jufo_2016")
    jufo_2017: EmptyNoneInt = Field(None, alias="Jufo_2017")
    jufo_2018: EmptyNoneInt = Field(None, alias="Jufo_2018")
    jufo_2019: EmptyNoneInt = Field(None, alias="Jufo_2019")
    jufo_2020: EmptyNoneInt = Field(None, alias="Jufo_2020")
    jufo_2021: EmptyNoneInt = Field(None, alias="Jufo_2021")
    jufo_2022: EmptyNoneInt = Field(None, alias="Jufo_2022")
    jufo_2023: EmptyNoneInt = Field(None, alias="Jufo_2023")
    field_codes: EmptyNoneStr = Field(None, alias="Fields")
    scientific: EmptyNoneBool = Field(None, alias="Scientific")
    professional: EmptyNoneBool = Field(None, alias="Professional")
    general: EmptyNoneBool = Field(None, alias="General")
    discipline: EmptyNoneStr = Field(None, alias="Field")
    subfields: EmptyNoneStr = Field(None, alias="Subfield")
    grounds_removal: EmptyNoneStr = Field(None, alias="Grounds_Removal")
    substitutive_channel: EmptyNoneStr = Field(None, alias="Substitutive_Channel")
    jufo_history: EmptyNoneStr = Field(None, alias="Jufo_history")

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    @property
    def isbn_prefixes(self) -> list[str]:
        """The ISBN roots of a book publisher, split from the joined string.

        The wire value carries them separated by semicolons with a trailing
        one (``"978-87-986655;978-87-988027;"``).
        """
        if not self.isbn:
            return []
        return [part for part in self.isbn.split(";") if part]

    @property
    def level_history(self) -> dict[int, int]:
        """The level of every evaluation year, parsed from ``jufo_history``."""
        if not self.jufo_history:
            return {}
        return {
            int(pair["year"]): int(pair["level"])
            for pair in _HistoryPair.finditer(self.jufo_history)
        }
