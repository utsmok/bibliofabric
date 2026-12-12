"""Pydantic models for Crossref API entities."""

from .agency import Agency, WorkAgency
from .base import (
    Contributor,
    CrossrefDate,
    FunderRef,
    IdSafeStr,
    IssnType,
    LicenseRef,
    SafeInt,
    SafeList,
    SafeStr,
    UpdateTo,
)
from .datacitation import DataCitation, DataCitationEnd
from .entities import CrossrefType, Funder, Journal, License, Member, Prefix
from .retraction_watch import RetractionWatchRecord
from .work import Work

__all__ = [
    "Agency",
    "Contributor",
    "CrossrefDate",
    "CrossrefType",
    "DataCitation",
    "DataCitationEnd",
    "Funder",
    "FunderRef",
    "IdSafeStr",
    "IssnType",
    "Journal",
    "License",
    "LicenseRef",
    "Member",
    "Prefix",
    "RetractionWatchRecord",
    "SafeInt",
    "SafeList",
    "SafeStr",
    "UpdateTo",
    "Work",
    "WorkAgency",
]
