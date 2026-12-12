"""Pure matching: title similarity, author overlap, candidate scoring, and the
comparison that turns differences into discrepancies."""

from __future__ import annotations

import re
from difflib import SequenceMatcher

from .models import WorkFields
from .results import FieldDiscrepancy

#: A candidate below this title similarity never counts as a match.
TITLE_FLOOR = 0.55

#: A candidate below this total score never counts as a match.
SCORE_FLOOR = 0.75

#: A matched title below this similarity is a major title discrepancy.
TITLE_MATCH_FLOOR = 0.9

#: Weights of the score parts; a missing part drops out and the rest renormalize.
_TITLE_WEIGHT = 0.6
_AUTHOR_WEIGHT = 0.25
_YEAR_WEIGHT = 0.15

_PUNCTUATION = re.compile(r"[^\w]+", re.UNICODE)


def normalize_title(title: str) -> str:
    """Return a title folded to lower-case words, for comparisons only."""
    return _PUNCTUATION.sub(" ", title.casefold()).strip()


def title_similarity(left: str, right: str) -> float:
    """Return 0.0 to 1.0 for how alike two titles read, ignoring case and punctuation."""
    if not left or not right:
        return 0.0
    return SequenceMatcher(None, normalize_title(left), normalize_title(right)).ratio()


def accepts(score: float, title_score: float) -> bool:
    """Whether a candidate counts as the match for the reference."""
    return score >= SCORE_FLOOR and title_score >= TITLE_FLOOR


def score(claimed: WorkFields, found: WorkFields) -> float:
    """Score a candidate record against the claimed fields, 0.0 to 1.0.

    The score weighs title similarity, author coverage, and year agreement
    (equal years score 1.0, a one-year difference scores 0.5, because print
    and online-first dates often differ by one). Fields the reference does
    not claim drop out of the weighted average.
    """
    parts: list[tuple[float, float]] = [
        (title_similarity(claimed.title or "", found.title or ""), _TITLE_WEIGHT)
    ]
    if claimed.authors and found.authors:
        hits = sum(1 for name in claimed.authors if name in found.authors)
        parts.append((hits / len(claimed.authors), _AUTHOR_WEIGHT))
    if claimed.year is not None and found.year is not None:
        distance = abs(claimed.year - found.year)
        parts.append(
            (1.0 if distance == 0 else 0.5 if distance == 1 else 0.0, _YEAR_WEIGHT)
        )
    weight = sum(w for _, w in parts)
    return sum(value * w for value, w in parts) / weight


def compare(expected: WorkFields, found: WorkFields) -> tuple[FieldDiscrepancy, ...]:
    """List every field where a source record disagrees with the reference.

    Author comparison looks at family names: a record counts as agreeing
    when it carries every author the reference claims, even when it carries
    more. Venue comparison ignores case and punctuation, because sources
    disagree about abbreviations and the word ``The``.
    """
    out: list[FieldDiscrepancy] = []
    source = found.source
    if expected.doi and found.doi and expected.doi != found.doi:
        out.append(FieldDiscrepancy("doi", expected.doi, found.doi, "major", source))
    if expected.title and found.title:
        similarity = title_similarity(expected.title, found.title)
        if similarity < TITLE_MATCH_FLOOR:
            out.append(
                FieldDiscrepancy("title", expected.title, found.title, "major", source)
            )
    if expected.authors and found.authors:
        missing = [name for name in expected.authors if name not in found.authors]
        if missing:
            out.append(
                FieldDiscrepancy(
                    "authors",
                    "; ".join(expected.authors),
                    "; ".join(found.authors),
                    "major",
                    source,
                )
            )
    if (
        expected.year is not None
        and found.year is not None
        and expected.year != found.year
    ):
        out.append(
            FieldDiscrepancy(
                "year", str(expected.year), str(found.year), "minor", source
            )
        )
    if (
        expected.venue
        and found.venue
        and normalize_title(expected.venue) != normalize_title(found.venue)
    ):
        out.append(
            FieldDiscrepancy("venue", expected.venue, found.venue, "minor", source)
        )
    if expected.volume and found.volume and expected.volume != found.volume:
        out.append(
            FieldDiscrepancy("volume", expected.volume, found.volume, "minor", source)
        )
    if expected.pages and found.pages and expected.pages != found.pages:
        out.append(
            FieldDiscrepancy("pages", expected.pages, found.pages, "minor", source)
        )
    return tuple(out)


__all__ = [
    "SCORE_FLOOR",
    "TITLE_FLOOR",
    "TITLE_MATCH_FLOOR",
    "accepts",
    "compare",
    "normalize_title",
    "score",
    "title_similarity",
]
