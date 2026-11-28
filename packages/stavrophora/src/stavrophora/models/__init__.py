"""Pydantic models for Crossref API entities."""

from .agency import Agency, WorkAgency
from .base import (
    Contributor,
    CrossRefDate,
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
from .entities import CrossRefType, Funder, Journal, License, Member, Prefix
from .work import Work

__all__ = [
    "Agency",
    "Contributor",
    "CrossRefDate",
    "CrossRefType",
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
    "SafeInt",
    "SafeList",
    "SafeStr",
    "UpdateTo",
    "Work",
    "WorkAgency",
]
