"""Async Gateway to Research resource clients; the sync twins are generated."""

from .client import UKRIGTR_API_BASE_URL, UkriGtrClient
from .v3 import (
    UKRIGTR_V3_API_PATH,
    UKRIGTR_V3_DIALECT,
    GtrV3,
    GtrV3Resource,
    V3AwardsResource,
    V3OrganisationsResource,
    V3OutcomesResource,
    V3PersonsResource,
)

__all__ = [
    "GtrV3",
    "GtrV3Resource",
    "UKRIGTR_API_BASE_URL",
    "UKRIGTR_V3_API_PATH",
    "UKRIGTR_V3_DIALECT",
    "UkriGtrClient",
    "V3AwardsResource",
    "V3OrganisationsResource",
    "V3OutcomesResource",
    "V3PersonsResource",
]
