"""Constants and path helpers of the bioRxiv API (``api.biorxiv.org``)."""

from datetime import date, datetime

from bibliofabric.exceptions import ConfigurationError

#: Base URL of the API; it serves bioRxiv and medRxiv.
BIORXIV_API_BASE_URL = "https://api.biorxiv.org"

#: The two preprint servers the API serves.
SERVERS = frozenset({"biorxiv", "medrxiv"})

#: Records per page of the ``details`` routes.
DETAILS_PAGE_SIZE = 30

#: Records per page of the ``pubs``, ``pub``, ``publisher``, and ``funder``
#: routes.
PUBLISHED_PAGE_SIZE = 100

#: Statistics intervals: monthly or yearly.
STATISTICS_INTERVALS = frozenset({"m", "y"})


def server_segment(server: str) -> str:
    """Return the lower-case server name or raise for an unknown one."""
    wanted = server.strip().lower()
    if wanted not in SERVERS:
        raise ConfigurationError(f"server must be one of {sorted(SERVERS)}.")
    return wanted


def date_range(start: date | str, end: date | str) -> str:
    """Return the ``YYYY-MM-DD/YYYY-MM-DD`` interval segment.

    Accepts ``date`` and ``datetime`` objects (a ``datetime`` counts as its
    own date) and strings in ``YYYY-MM-DD`` form. A date that does not
    exist, such as ``2026-02-31``, and unparsed strings raise
    :class:`ConfigurationError`.
    """
    first = _as_date(start)
    last = _as_date(end)
    if first > last:
        raise ConfigurationError(
            f"start {first.isoformat()} lies after end {last.isoformat()}."
        )
    return f"{first.isoformat()}/{last.isoformat()}"


def _as_date(value: date | str) -> date:
    """Parse one bound of :func:`date_range`."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ConfigurationError(
            f"start and end must be dates in YYYY-MM-DD form, got {value!r}."
        ) from None


__all__ = [
    "BIORXIV_API_BASE_URL",
    "DETAILS_PAGE_SIZE",
    "PUBLISHED_PAGE_SIZE",
    "SERVERS",
    "STATISTICS_INTERVALS",
    "date_range",
    "server_segment",
]
