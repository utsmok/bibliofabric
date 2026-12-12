"""The source-neutral record that every export writer reads.

Each client that returns scholarly works registers an adapter on
:func:`as_record` in its own ``export`` module, so a writer accepts the work
models of any client, or an :class:`ExportRecord` built by hand.
"""

from dataclasses import dataclass, field
from functools import singledispatch
from typing import Any, Literal

WorkType = Literal[
    "article",
    "book",
    "chapter",
    "conference-paper",
    "dataset",
    "preprint",
    "report",
    "thesis",
    "software",
    "other",
]


@dataclass(frozen=True, slots=True)
class ExportAuthor:
    """One author: the display name, plus the parts when the source splits them."""

    name: str
    family: str | None = None
    given: str | None = None
    orcid: str | None = None
    affiliations: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ExportRecord:
    """A work, reduced to the fields that the export formats can carry.

    ``source`` is the client module that produced the record (``"openalex"``)
    and ``source_id`` its identifier there. ``references`` holds the cited
    works as DOIs when the source gives them, otherwise as the source's own
    identifiers or citation strings. Identifiers are normalized: a bare DOI
    in lower case, a bare ORCID, a bare PMID.
    """

    title: str | None = None
    type: WorkType = "other"
    authors: tuple[ExportAuthor, ...] = ()
    year: int | None = None
    date: str | None = None
    venue: str | None = None
    venue_abbreviation: str | None = None
    volume: str | None = None
    issue: str | None = None
    first_page: str | None = None
    last_page: str | None = None
    publisher: str | None = None
    doi: str | None = None
    url: str | None = None
    issns: tuple[str, ...] = ()
    isbns: tuple[str, ...] = ()
    pmid: str | None = None
    arxiv_id: str | None = None
    abstract: str | None = None
    keywords: tuple[str, ...] = ()
    language: str | None = None
    license: str | None = None
    references: tuple[str, ...] = ()
    cited_by_count: int | None = None
    funders: tuple[str, ...] = ()
    source: str | None = None
    source_id: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)


@singledispatch
def as_record(work: object) -> ExportRecord:
    """Convert a work model of any client to an :class:`ExportRecord`.

    Raises:
        TypeError: when no client registered an adapter for the type.
    """
    raise TypeError(
        f"no export adapter for {type(work).__module__}.{type(work).__qualname__}; "
        "build an ExportRecord by hand"
    )


@as_record.register
def _(work: ExportRecord) -> ExportRecord:
    return work


__all__ = ["ExportAuthor", "ExportRecord", "WorkType", "as_record"]
