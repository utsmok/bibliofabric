"""Lossy export writers for BibTeX, RIS, Web of Science tagged text, and bibliometrix."""

from .bibliometrix import to_bibliometrix
from .bibtex import to_bibtex
from .record import ExportAuthor, ExportRecord, WorkType, as_record
from .ris import to_ris
from .venue import ExportVenue, as_venue, venue_issns, venue_to_bibtex, venue_to_ris
from .wos import to_wos

__all__ = [
    "ExportAuthor",
    "ExportRecord",
    "ExportVenue",
    "WorkType",
    "as_record",
    "as_venue",
    "to_bibliometrix",
    "to_bibtex",
    "to_ris",
    "to_wos",
    "venue_issns",
    "venue_to_bibtex",
    "venue_to_ris",
]
