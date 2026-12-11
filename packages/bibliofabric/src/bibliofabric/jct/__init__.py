"""bibliofabric.jct: Python interface for the cOAlition S Journal Checker
Tool published transformative-agreement data."""

from ._async.client import JctClient
from ._async.resources import AgreementsResource, SheetsResource
from ._sync.client import JctSyncClient
from ._sync.resources import AgreementsSyncResource, SheetsSyncResource
from .config import JctSettings
from .dialect import JCT_API_BASE_URL, JCT_INDEX_URL
from .models import (
    AgreementIndex,
    AgreementIndexEntry,
    AgreementSheet,
    AgreementSheetRow,
)
from .sheet_csv import iter_index_rows, iter_sheet_rows

__all__ = [
    "AgreementIndex",
    "AgreementIndexEntry",
    "AgreementsResource",
    "AgreementsSyncResource",
    "AgreementSheet",
    "AgreementSheetRow",
    "iter_index_rows",
    "iter_sheet_rows",
    "JCT_API_BASE_URL",
    "JCT_INDEX_URL",
    "JctClient",
    "JctSettings",
    "JctSyncClient",
    "SheetsResource",
    "SheetsSyncResource",
]
