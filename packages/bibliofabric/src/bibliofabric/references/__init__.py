"""Reference checking against Crossref, OpenAlex, and the DOI proxy.

``check_references`` resolves a list of references (DOIs, title metadata,
or raw citation strings) and reports per reference what matched, which
fields disagree, and how serious each disagreement is.
``checked_bibtex`` builds a BibTeX entry from Crossref metadata and reports
what OpenAlex disputes.
"""

from ._async.checker import DEFAULT_CONCURRENCY, check_references, checked_bibtex
from ._sync.checker import (
    check_references as check_references_sync,
    checked_bibtex as checked_bibtex_sync,
)
from .fields import crossref_fields, openalex_fields, reference_fields
from .models import ReferenceInput, WorkFields, parse_citation
from .results import (
    CheckedBibtex,
    FieldDiscrepancy,
    ReferenceCheck,
    SourceMatch,
    worst_label,
)

__all__ = [
    "DEFAULT_CONCURRENCY",
    "CheckedBibtex",
    "FieldDiscrepancy",
    "ReferenceCheck",
    "ReferenceInput",
    "SourceMatch",
    "WorkFields",
    "check_references",
    "check_references_sync",
    "checked_bibtex",
    "checked_bibtex_sync",
    "crossref_fields",
    "openalex_fields",
    "parse_citation",
    "reference_fields",
    "worst_label",
]
