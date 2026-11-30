"""Pydantic models for the CORE API v3 entities."""

from .common import (
    Author,
    Identifier,
    JournalSummary,
    Language,
    Link,
    Reference,
)
from .discovery import DiscoveryResult, RecommendationRequest
from .records import (
    DataProvider,
    DataProviderLocation,
    Journal,
    Output,
    Work,
)
from .stats import (
    DataProviderStats,
    JournalStats,
    OutputStats,
    WorkStats,
)

__all__ = [
    "Author",
    "DataProvider",
    "DataProviderLocation",
    "DataProviderStats",
    "DiscoveryResult",
    "Identifier",
    "Journal",
    "JournalStats",
    "JournalSummary",
    "Language",
    "Link",
    "Output",
    "OutputStats",
    "RecommendationRequest",
    "Reference",
    "Work",
    "WorkStats",
]
