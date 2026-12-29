"""The reference a caller wants checked, and the fields both sides compare.

The module is pure: it never sends requests, so both the async checker and
its generated sync twin import it unchanged.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass

from bibliofabric.ids import normalize_doi

_YEAR_PATTERN = re.compile(r"\b(?:19|20)\d{2}\b")
_DOI_PATTERN = re.compile(r"\b10\.\d{4,9}/\S*")
_NAME_SPLIT_PATTERN = re.compile(r"\s*(?:,|;|&|\band\b)\s*")
_INITIAL_PATTERN = re.compile(r"^[A-Za-z]\.?(?:[A-Za-z]\.)*$")
_NAME_SUFFIXES = frozenset({"jr", "jr.", "ii", "iii", "iv", "phd", "ph.d."})


@dataclass(frozen=True, slots=True)
class ReferenceInput:
    """One reference to check.

    Either ``doi`` or ``title`` must be present. A reference with a DOI is
    resolved through the DOI proxy and matched by identifier; a reference
    with a title is matched by search. The remaining fields sharpen the
    match and feed the discrepancy report. ``raw`` keeps the original
    citation string when the reference was parsed from one.
    """

    doi: str | None = None
    title: str | None = None
    authors: tuple[str, ...] = ()
    year: int | None = None
    venue: str | None = None
    volume: str | None = None
    pages: str | None = None
    raw: str | None = None

    def __post_init__(self) -> None:
        if not self.doi and not self.title:
            raise ValueError("a reference needs a DOI or a title")
        if self.doi is not None:
            object.__setattr__(self, "doi", normalize_doi(self.doi))


@dataclass(frozen=True, slots=True)
class WorkFields:
    """A work reduced to the fields a reference check compares.

    ``authors`` holds family names, lower cased and deduplicated, because
    family names are the only author part both Crossref and OpenAlex always
    carry. ``volume`` and ``pages`` only exist where the source reports them
    (OpenAlex does not), so the checker skips them there.
    """

    source: str
    doi: str | None = None
    title: str | None = None
    authors: tuple[str, ...] = ()
    year: int | None = None
    venue: str | None = None
    volume: str | None = None
    pages: str | None = None


def family_name(name: str) -> str:
    """Return the family name of one author string.

    Handles the two common layouts: ``Family, Given`` and ``Given Family``.
    Initials and name suffixes such as ``Jr.`` are dropped, and the result
    is lower cased, so that comparisons do not depend on capitalization.
    """
    cleaned = name.strip()
    if "," in cleaned:
        cleaned = cleaned.split(",", 1)[0]
    tokens = [
        token
        for token in cleaned.split()
        if token.casefold() not in _NAME_SUFFIXES and not _INITIAL_PATTERN.match(token)
    ]
    return tokens[-1].casefold() if tokens else cleaned.casefold()


def family_names(names: Iterable[str]) -> tuple[str, ...]:
    """Return the deduplicated family names of an author list, in order."""
    seen: dict[str, None] = {}
    for name in names:
        family = family_name(name)
        if family:
            seen.setdefault(family)
    return tuple(seen)


_INITIAL_PERIOD = "\x00"


def _is_initials(token: str) -> bool:
    """Whether a split token is only initials and suffixes, so part of the previous name."""
    words = token.strip("& ").split()
    return bool(words) and all(
        _INITIAL_PATTERN.match(word) or word.casefold() in _NAME_SUFFIXES
        for word in words
    )


def _split_authors(block: str) -> tuple[str, ...]:
    """Split an author block into name strings.

    Commas separate names just as often as they join ``Family, Given``, so a
    comma split token that holds only initials is glued back onto the
    previous name.
    """
    names: list[str] = []
    for token in _NAME_SPLIT_PATTERN.split(block):
        stripped = token.strip().strip(",")
        # "et al." names no author.
        if not stripped or stripped.rstrip(".").casefold() == "et al":
            continue
        if names and _is_initials(stripped):
            names[-1] = f"{names[-1]}, {stripped}"
        else:
            names.append(stripped)
    return tuple(names)


def _sentences(text: str) -> list[str]:
    """Split on sentence periods while protecting the periods of initials.

    A period after one letter starts a new sentence only when a real word
    follows, so that ``P. C.`` stays one name while ``Lariviere, V. The
    state of OA`` splits after the author block. A title that starts with a
    one-letter word (``A``, ``I``) still starts a sentence, and ``et al.``
    does not: ``J.P. et al. A study`` splits after ``al``.
    """
    protected = re.sub(r"\b([A-Za-z])\.", _INITIAL_PERIOD.join((r"\1", "")), text)
    protected = re.sub(
        f"{_INITIAL_PERIOD} (?![eE][tT] [aA][lL]\\b)(?=[A-Za-z][A-Za-z]|[A-Za-z] [a-z])",
        ". ",
        protected,
    )
    return [
        part.replace(_INITIAL_PERIOD, ".").strip(" .;\u2013\u2014")
        for part in protected.split(". ")
    ]


#: A sentence count of two or more means the text before the year carries an
#: author block and a title.
_AUTHOR_AND_TITLE_SEGMENTS = 2


def _venue_candidate(sentence: str) -> str | None:
    """Return the venue part of a sentence, when it does not start with a number."""
    candidate = sentence.split(",", 1)[0].strip()
    candidate = re.sub(r"\s*\(\d{4}\)$", "", candidate).strip()
    if candidate and not candidate[0].isdigit():
        return candidate
    return None


def parse_citation(text: str) -> ReferenceInput:
    """Parse a raw citation string into a :class:`ReferenceInput`.

    The parser extracts a DOI and a year by pattern. The text before the
    year splits into an author block and a title on sentence boundaries,
    and the text after the year contributes a venue when it looks like one.
    Everything it cannot find stays empty; pass the fields explicitly when
    a citation string is ambiguous. A string with no title and no DOI
    raises the same :exc:`ValueError` as a hand-built empty reference.
    """
    doi_match = _DOI_PATTERN.search(text)
    doi = normalize_doi(doi_match.group(0)) if doi_match else None
    # The first year is the publication year; later ones are volume
    # numbers, page ranges, or access dates.
    year_matches = list(_YEAR_PATTERN.finditer(text))
    year = int(year_matches[0].group(0)) if year_matches else None
    year_start = year_matches[0].start() if year_matches else len(text)
    year_end = year_matches[0].end() if year_matches else 0

    head = [part for part in _sentences(text[:year_start]) if part]
    authors: tuple[str, ...] = ()
    title: str | None = None
    venue: str | None = None
    if year is None:
        # Without a year there is no before/after split: the segments before
        # the first sentence boundary are the only structure available.
        if len(head) >= _AUTHOR_AND_TITLE_SEGMENTS:
            authors = _split_authors(head[0])
            title = head[1]
        elif head and (doi is None or normalize_doi(head[0]) != doi):
            title = head[0]
    else:
        tail = [part for part in _sentences(text[year_end:].lstrip(" )")) if part]
        if head:
            # A year in parentheses ("Authors (2013). Title.") leaves no
            # sentence boundary before it, so the title arrives after the year.
            head[-1] = re.sub(r"\(\d{4}$", "", head[-1]).strip(" (") or head[-1]
        if len(head) >= _AUTHOR_AND_TITLE_SEGMENTS:
            authors = _split_authors(head[0])
            title = head[1]
            venue = _venue_candidate(tail[0] if tail else "")
        elif head and tail:
            authors = _split_authors(head[0])
            title = tail[0]
            venue = _venue_candidate(tail[1] if len(tail) > 1 else "")
        elif head:
            title = head[0]
        elif tail:
            title = tail[0]
    return ReferenceInput(
        doi=doi,
        title=title,
        authors=authors,
        year=year,
        venue=venue,
        raw=text,
    )


__all__ = [
    "ReferenceInput",
    "WorkFields",
    "family_name",
    "family_names",
    "parse_citation",
]
