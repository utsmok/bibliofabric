"""bibliofabric.clinicaltrials: Python interface for the ClinicalTrials.gov Data API v2."""

from ._async.client import ClinicalTrialsClient
from ._async.resources import StatsResource, StudiesResource
from ._sync.client import ClinicalTrialsSyncClient
from ._sync.resources import StatsSyncResource, StudiesSyncResource
from .config import ClinicalTrialsSettings
from .filters import StudyFilters
from .models import (
    DateStruct,
    DerivedSection,
    EnumInfo,
    FieldNode,
    FieldValuesStats,
    GzipStats,
    ListSizes,
    PartialDateStruct,
    ProtocolSection,
    ResultsSection,
    SearchArea,
    SearchDocument,
    Study,
    Version,
)

__all__ = [
    "ClinicalTrialsClient",
    "ClinicalTrialsSettings",
    "ClinicalTrialsSyncClient",
    "StudiesResource",
    "StudiesSyncResource",
    "StatsResource",
    "StatsSyncResource",
    "StudyFilters",
    "Study",
    "FieldNode",
    "SearchDocument",
    "SearchArea",
    "EnumInfo",
    "GzipStats",
    "FieldValuesStats",
    "ListSizes",
    "Version",
    "DateStruct",
    "PartialDateStruct",
    "ProtocolSection",
    "ResultsSection",
    "DerivedSection",
]
