"""Venue writers: journals as BibTeX ``@periodical`` entries and RIS records.

A shortlist of journals exports as its own records, not as works. The
:class:`ExportVenue` carries what a venue record needs (title, ISSN-L,
ISSNs, publisher, homepage URL); the client ``export`` modules register
:func:`as_venue` adapters for their journal models, so
:func:`venue_to_bibtex` and :func:`venue_to_ris` accept the venue models
of any client that ships an adapter. Both writers keep every field of
:class:`ExportVenue`; nothing drops.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from functools import singledispatch

from ._util import dedupe_key, flatten_lines
from .bibtex import _escape, _first_title_word


@dataclass(frozen=True, slots=True)
class ExportVenue:
    """A journal or other venue, reduced to what an export format carries.

    ``issn_l`` is the linking ISSN, and ``issns`` the ISSNs under it
    (print and electronic). Both writers write the ISSN-L first.
    """

    title: str
    issn_l: str | None = None
    issns: tuple[str, ...] = ()
    publisher: str | None = None
    url: str | None = None


@singledispatch
def as_venue(venue: object) -> ExportVenue:
    """Convert a venue model of any client to an :class:`ExportVenue`.

    Raises:
        TypeError: when no client registered an adapter for the type.
    """
    raise TypeError(
        f"no venue adapter for {type(venue).__module__}.{type(venue).__qualname__}; "
        "build an ExportVenue by hand"
    )


@as_venue.register
def _(venue: ExportVenue) -> ExportVenue:
    return venue


def venue_issns(venue: ExportVenue) -> tuple[str, ...]:
    """ISSNs for export: the ISSN-L first, duplicates dropped, order kept."""
    seen: dict[str, None] = {}
    for issn in (venue.issn_l, *venue.issns):
        if issn:
            seen[issn] = None
    return tuple(seen)


def _venue_key(
    venue: ExportVenue,
    used: set[str],
    next_suffix: dict[str, int] | None = None,
) -> str:
    """The first title word as the citation key, with collision suffixes."""
    return dedupe_key(_first_title_word(venue.title), used, next_suffix=next_suffix)


def _venue_entry(
    venue: ExportVenue,
    used: set[str],
    next_suffix: dict[str, int] | None = None,
) -> str:
    lines = [f"@periodical{{{_venue_key(venue, used, next_suffix)},"]

    def add(key: str, value: str | None) -> None:
        if value:
            lines.append(f"  {key} = {{{_escape(value)}}},")

    add("title", venue.title)
    add("publisher", venue.publisher)
    issns = venue_issns(venue)
    if issns:
        add("issn", " ".join(issns))
    add("url", venue.url)
    lines.append("}")
    return "\n".join(lines)


def venue_to_bibtex(venues: Iterable[object]) -> str:
    """Render venues as BibTeX ``@periodical`` entries.

    Every input is converted with :func:`as_venue`, so the items can be
    client venue models or hand-built :class:`ExportVenue` objects.
    Citation keys are the first title word, with ``a``, ``b``, ...
    suffixes on collision; the same list always produces the same keys.
    ``@periodical`` is the entry type for a periodical as its own work;
    JabRef and biblatex import it, and generic BibTeX readers keep the
    fields.

    Args:
        venues: Venue models or :class:`ExportVenue` objects.

    Returns:
        The BibTeX source with one entry per venue, or ``""`` for none.
    """
    used: set[str] = set()
    next_suffix: dict[str, int] = {}
    entries = [_venue_entry(as_venue(venue), used, next_suffix) for venue in venues]
    return "\n\n".join(entries) + ("\n" if entries else "")


def _venue_lines(venue: ExportVenue) -> list[str]:
    lines = ["TY  - JOUR"]
    if venue.title:
        title = flatten_lines(venue.title)
        lines.extend((f"TI  - {title}", f"JO  - {title}", f"JF  - {title}"))
    lines.extend(f"SN  - {issn}" for issn in venue_issns(venue))
    if venue.publisher:
        lines.append(f"PB  - {flatten_lines(venue.publisher)}")
    if venue.url:
        lines.append(f"UR  - {flatten_lines(venue.url)}")
    lines.append("ER  -")
    return lines


def venue_to_ris(venues: Iterable[object]) -> str:
    """Render venues as RIS records.

    Every input is converted with :func:`as_venue`, so the items can be
    client venue models or hand-built :class:`ExportVenue` objects. Each
    record is a ``TY  - JOUR`` block whose journal tags carry the title:
    ``TI``, ``JO``, and ``JF``, because readers differ on which tag
    holds the journal name. One ``SN`` line follows per ISSN, ISSN-L
    first; ``PB`` and ``UR`` carry the publisher and homepage URL. The
    file uses LF line endings, as :func:`bibliofabric.export.to_ris` does.

    Args:
        venues: Venue models or :class:`ExportVenue` objects.

    Returns:
        The RIS text with LF line endings, or ``""`` for no venues.
    """
    chunks = ["\n".join(_venue_lines(as_venue(venue))) for venue in venues]
    return "\n\n".join(chunks) + ("\n" if chunks else "")


__all__ = ["ExportVenue", "as_venue", "venue_issns", "venue_to_bibtex", "venue_to_ris"]
