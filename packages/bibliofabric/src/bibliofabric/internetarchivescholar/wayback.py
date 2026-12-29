"""Wayback Machine capture URLs.

A capture URL is ``https://web.archive.org/web/<timestamp>/<original-url>``.
The Wayback Machine answers it with an HTML viewer page around the archived
copy when the request looks like a browser navigation, and with the
archived bytes themselves for the raw form, which inserts the modifier
``id_`` after the timestamp.
"""

import re
from datetime import UTC, datetime

#: A capture timestamp names at least a year and at most a second.
_YEAR_DIGITS = 4
_SECOND_DIGITS = 14

#: A capture URL, split into the prefix, the timestamp, the optional
#: two-letter modifier that follows it (``id_``, ``if_``, ...), and the
#: original URL.
_CAPTURE_RE = re.compile(
    rf"^(https?://web\.archive\.org/web/)(\d{{{_YEAR_DIGITS},{_SECOND_DIGITS}}})"
    rf"([a-z]{{2}}_)?(/.+)$",
    re.IGNORECASE,
)


def raw_capture_url(capture_url: str) -> str:
    """Return the raw (``id_``) form of a Wayback capture URL.

    The raw form serves the archived bytes; the plain form serves the
    viewer page to several request shapes. A URL that is not a Wayback
    capture comes back unchanged, and a URL that already carries a modifier
    has it replaced.
    """
    match = _CAPTURE_RE.match(capture_url.strip())
    if match is None:
        return capture_url
    prefix, timestamp, _modifier, rest = match.groups()
    return f"{prefix}{timestamp}id_{rest}"


def parse_capture(capture_url: str) -> tuple[str, str] | None:
    """Return ``(timestamp, original_url)`` of a capture URL, or ``None``.

    ``timestamp`` is the 4 to 14 digit capture time the URL carries.
    """
    match = _CAPTURE_RE.match(capture_url.strip())
    if match is None:
        return None
    _prefix, timestamp, _modifier, rest = match.groups()
    return timestamp, rest.lstrip("/")


def capture_time(timestamp: str) -> datetime | None:
    """Return the capture time of a Wayback timestamp in UTC.

    A partial timestamp (a year and month, ``201711``) pads the missing
    fields with zeros. A value that is not 4 to 14 digits returns ``None``.
    """
    if not timestamp.isdigit() or not _YEAR_DIGITS <= len(timestamp) <= _SECOND_DIGITS:
        return None
    # The missing date fields fill with January 1st and the missing time
    # with midnight: a month of 0 is not a date.
    padded = (timestamp + "0101")[:8] + (timestamp[8:] + "000000")[:6]
    try:
        return datetime.strptime(padded, "%Y%m%d%H%M%S").replace(tzinfo=UTC)
    except ValueError:
        return None


__all__ = ["capture_time", "parse_capture", "raw_capture_url"]
