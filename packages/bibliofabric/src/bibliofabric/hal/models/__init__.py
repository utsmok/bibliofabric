"""Pydantic models of the HAL client."""

from .document import HalDocument
from .reference import (
    Doctype,
    HalAuthor,
    HalDomain,
    HalInstance,
    HalJournal,
    HalMetadata,
    HalProject,
    HalStructure,
)

__all__ = [
    "Doctype",
    "HalAuthor",
    "HalDocument",
    "HalDomain",
    "HalInstance",
    "HalJournal",
    "HalMetadata",
    "HalProject",
    "HalStructure",
]
