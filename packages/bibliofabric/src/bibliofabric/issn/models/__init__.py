"""Pydantic models for the ISSN Portal client."""

from .ltwa import LtwaEntry, LtwaPage
from .record import (
    GenerationActivity,
    HasPart,
    IdentifiedBy,
    IsPartOf,
    IssnLRecord,
    IssnRecord,
    LangString,
    RecordAttribution,
    RecordProvenance,
    TitleValue,
)
from .search import OtherMedium, SearchHit, SearchPage

__all__ = [
    "GenerationActivity",
    "HasPart",
    "IdentifiedBy",
    "IsPartOf",
    "IssnLRecord",
    "LangString",
    "LtwaEntry",
    "LtwaPage",
    "OtherMedium",
    "RecordAttribution",
    "RecordProvenance",
    "SearchHit",
    "SearchPage",
    "TitleValue",
    "IssnRecord",
]
