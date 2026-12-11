"""Pydantic filter models and identifier checks for the JUFO API.

The v1.1 search route reads one parameter per criterion (``nimi``, ``issn``,
``isbn``, ``lyhenne``, ``tyyppi``). The v2 search route reads ``name``,
``title``, ``issn``, ``isbn``, ``abbr``, ``type``, ``min_modified``, and
``max_modified``. Unknown parameters are silently ignored upstream, so every
model here allows extra fields: an extra criterion travels as its own
parameter and the API decides whether it matches. The v1.1 resource base
rejects criterion-free searches before sending.
"""

import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from bibliofabric import normalize_issn
from bibliofabric.exceptions import ConfigurationError

#: Wire name of the type filter on the search route.
TYPE_FILTER_PARAM = "tyyppi"

#: Publication channel types accepted by the ``tyyppi`` filter.
ChannelType = Literal[1, 2, 3]

#: Wire name of the type filter on the v2 search route.
V2_TYPE_FILTER_PARAM = "type"

#: Channel types accepted by the v2 ``type`` filter.
V2ChannelType = Literal["series", "bookpublisher", "conference"]

#: Values of the v2 ``type`` filter, spelled the way the API accepts them.
#: They differ from the ``type.id`` of a record (``"Series"``,
#: ``"Book publisher"``, ``"Conference"``).
V2_CHANNEL_TYPES = frozenset({"series", "bookpublisher", "conference"})

_ISSN_RE = re.compile(r"^\d{4}-\d{3}[\dX]$")
_ISBN_PREFIX_RE = re.compile(r"^\d+(-\d+)+$")
_ABBREVIATION_RE = re.compile(r"^[A-Za-z0-9 ._-]+$")


def _has_valid_check_digit(issn: str) -> bool:
    """Return ``True`` when the ISSN check digit matches ISO 3297 modulo 11."""
    digits = issn.replace("-", "")
    total = sum(
        int(digit) * weight
        for digit, weight in zip(digits[:7], range(8, 1, -1), strict=True)
    )
    remainder = total % 11
    expected = "0" if remainder == 0 else "X" if remainder == 1 else str(11 - remainder)
    return digits[7].upper() == expected


def require_issn(value: str) -> str:
    """Return the ISSN in hyphenated uppercase form after a check digit check.

    Compact valid ISSNs (``02625253``) normalize into the hyphenated form
    the route matches. A wrong check digit would only answer an empty
    result upstream, so it raises :class:`ConfigurationError`.
    """
    normalized = normalize_issn(value)
    if not _ISSN_RE.fullmatch(normalized) or not _has_valid_check_digit(normalized):
        raise ConfigurationError(
            f"{value!r} is not a usable ISSN for the JUFO API; pass the "
            "hyphenated form, for example '0262-5253'."
        )
    return normalized


def require_isbn_prefix(value: str) -> str:
    """Return the ISBN prefix after a shape check.

    The route matches the stored hyphenated prefixes literally, so the
    value must carry hyphens exactly as they should appear in the stored
    form (``978-87-7496``, not ``978877496``); a hyphen-less value can
    never match and raises.
    """
    text = value.strip()
    if not text or not _ISBN_PREFIX_RE.fullmatch(text):
        raise ConfigurationError(
            f"{value!r} is not a usable ISBN prefix for the JUFO API; pass "
            "the hyphenated root, for example '978-87-7496'."
        )
    return text


def require_abbreviation(value: str) -> str:
    """Return the conference abbreviation after a shape check."""
    text = value.strip()
    if not text or not _ABBREVIATION_RE.fullmatch(text):
        raise ConfigurationError(
            f"{value!r} is not a usable conference abbreviation for the "
            "JUFO API; pass letters, digits, spaces, dots, underscores, or "
            "hyphens, for example 'SIGCOMM'."
        )
    return text


_StrictConfig = ConfigDict(extra="allow", populate_by_name=True)


def require_modified_date(value: str) -> str:
    """Return the modified bound in ISO ``YYYY-MM-DD`` form after a date check.

    The v2 API answers a malformed ``min_modified`` or ``max_modified`` with
    an empty-bodied HTTP 500; the check keeps that from happening.
    """
    try:
        parsed = date.fromisoformat(str(value).strip())
    except ValueError:
        raise ConfigurationError(
            f"{value!r} is not a YYYY-MM-DD date; the JUFO v2 API answers a "
            "malformed modified bound with HTTP 500."
        ) from None
    return parsed.isoformat()


class JournalFilters(BaseModel):
    """Filter model for the journal and series search.

    Only ``issn`` exists upstream; ``query=`` carries the name search.
    """

    model_config = _StrictConfig

    issn: str | None = None


class BookPublisherFilters(BaseModel):
    """Filter model for the book publisher search.

    Only ``isbn_prefix`` (wire name ``isbn``) exists upstream; ``query=``
    carries the name search.
    """

    model_config = _StrictConfig

    isbn_prefix: str | None = Field(None, alias="isbn")


class ConferenceFilters(BaseModel):
    """Filter model for the conference search.

    ``issn`` matches conference proceedings that carry one, and
    ``abbreviation`` (wire name ``lyhenne``) matches the established
    abbreviation. ``query=`` carries the name search.
    """

    model_config = _StrictConfig

    issn: str | None = None
    abbreviation: str | None = Field(None, alias="lyhenne")


class ChannelFilters(BaseModel):
    """Filter model for the cross-type channel search.

    ``channel_type`` (wire name ``tyyppi``) restricts the answer to one
    publication channel type: ``1`` journals and series, ``2`` book
    publishers, ``3`` conferences. Without it, all types match.
    """

    model_config = _StrictConfig

    issn: str | None = None
    isbn_prefix: str | None = Field(None, alias="isbn")
    abbreviation: str | None = Field(None, alias="lyhenne")
    channel_type: ChannelType | None = Field(None, alias=TYPE_FILTER_PARAM)


class V2SearchFilters(BaseModel):
    """Filter model for the v2 channel search (``client.v2.search``).

    ``name`` matches the title with the words in order and the last word as
    a prefix; ``title`` matches the title as free text; both are accepted by
    the live route. ``isbn`` matches a stored ISBN root prefix and needs its
    hyphens; ``type`` takes ``series``, ``bookpublisher``, or
    ``conference``; the modified bounds take ``YYYY-MM-DD`` dates. A search
    without any criterion is allowed on v2 and pages the whole database.
    """

    model_config = _StrictConfig

    name: str | None = None
    title: str | None = None
    issn: str | None = None
    isbn_prefix: str | None = Field(None, alias="isbn")
    abbreviation: str | None = Field(None, alias="abbr")
    channel_type: V2ChannelType | None = Field(None, alias=V2_TYPE_FILTER_PARAM)
    min_modified: date | None = None
    max_modified: date | None = None


__all__ = [
    "BookPublisherFilters",
    "ChannelFilters",
    "ConferenceFilters",
    "JournalFilters",
    "V2SearchFilters",
    "V2_CHANNEL_TYPES",
    "require_abbreviation",
    "require_isbn_prefix",
    "require_issn",
    "require_modified_date",
]
