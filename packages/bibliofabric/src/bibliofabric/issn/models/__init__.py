"""Pydantic models for the ISSN Portal client."""

from .ltwa import LtwaEntry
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
from .search import OtherMedium, SearchHit

__all__ = [
    "GenerationActivity",
    "HasPart",
    "IdentifiedBy",
    "IsPartOf",
    "IssnLRecord",
    "IssnRecord",
    "LangString",
    "LtwaEntry",
    "OtherMedium",
    "RecordAttribution",
    "RecordProvenance",
    "SearchHit",
    "TitleValue",
]
