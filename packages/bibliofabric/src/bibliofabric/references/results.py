"""The result of one reference check.

The dataclasses carry what the caller triages: a status, a major or minor
label, the matched record per source, and every field that disagrees with
the reference. The module is pure.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .models import ReferenceInput

Status = Literal["verified", "mismatch", "not_found", "error"]
"""What a reference check concluded.

``verified`` means the reference matched a record in every queried source
without disagreeing fields; ``mismatch`` means it matched but disagrees in
at least one field; ``not_found`` means no source produced a match (or the
DOI does not resolve); ``error`` means a request failed, with the exception
attached.
"""

Severity = Literal["major", "minor"]
"""How serious a disagreement or a failed check is.

``major`` covers the DOI, the title, or the authors, and a reference that
was not found. ``minor`` covers venue name, version, year, volume, and
pages.
"""


@dataclass(frozen=True, slots=True)
class FieldDiscrepancy:
    """One field where the reference and a source record disagree.

    ``expected`` is what the reference claims and ``found`` what the source
    reports, both as display strings. ``source`` names the source whose
    record was compared (``"crossref"`` or ``"openalex"``).
    """

    field: str
    expected: str | None
    found: str | None
    severity: Severity
    source: str


@dataclass(frozen=True, slots=True)
class SourceMatch:
    """How one source answered for one reference.

    ``record`` holds the matched work model of that client, and ``score``
    the match score from 0.0 to 1.0; both are ``None`` for the DOI proxy,
    which answers existence only.
    """

    source: str
    matched: bool
    record: object | None = None
    score: float | None = None


@dataclass(frozen=True, slots=True)
class ReferenceCheck:
    """The outcome of checking one reference.

    ``label`` is ``None`` only when the status is ``error``; a caller that
    cares about serious problems should treat ``error`` as its own bucket.
    ``error`` carries the exception that made the check fail; throttling
    and other API failures surface here, never as ``not_found``.
    """

    reference: ReferenceInput
    status: Status
    label: Severity | None
    sources: tuple[SourceMatch, ...] = ()
    discrepancies: tuple[FieldDiscrepancy, ...] = ()
    error: Exception | None = None


@dataclass(frozen=True, slots=True)
class CheckedBibtex:
    """A BibTeX entry built from Crossref metadata, plus what OpenAlex disputes."""

    bibtex: str
    discrepancies: tuple[FieldDiscrepancy, ...] = ()
    label: Severity | None = None


def worst_label(discrepancies: tuple[FieldDiscrepancy, ...]) -> Severity | None:
    """Return ``major`` when any discrepancy is major, ``minor`` when any is minor."""
    if any(item.severity == "major" for item in discrepancies):
        return "major"
    if discrepancies:
        return "minor"
    return None


__all__ = [
    "CheckedBibtex",
    "FieldDiscrepancy",
    "ReferenceCheck",
    "SourceMatch",
    "Severity",
    "Status",
    "worst_label",
]
