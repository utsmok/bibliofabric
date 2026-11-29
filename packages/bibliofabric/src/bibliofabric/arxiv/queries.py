"""Helpers that build arXiv ``search_query`` strings.

The arXiv search syntax has field prefixes (``ti:``, ``au:``, ``abs:``,
``cat:``, ``all:``), phrase quoting, and 12-digit GMT stamps for the
``submittedDate`` and ``lastUpdatedDate`` range fields. These helpers build
single clauses and join them, so callers do not hand-assemble the syntax.
"""

from datetime import UTC, date, datetime

from bibliofabric.exceptions import ConfigurationError

#: Operators the arXiv search syntax knows.
OPERATORS = ("AND", "OR", "ANDNOT")

#: Format of the GMT stamps in date ranges (minute precision).
_STAMP = "%Y%m%d%H%M"


def clause(prefix: str, value: str) -> str:
    """Return one ``prefix:value`` clause of the arXiv search syntax.

    The value is stripped; a value with whitespace is wrapped in double
    quotes, which arXiv reads as an exact phrase. Raises
    :class:`ConfigurationError` when the value is empty or contains a
    double quote, which the syntax has no escape for.
    """
    stripped = value.strip()
    if not stripped:
        raise ConfigurationError(f"The value of '{prefix}:' must not be empty.")
    if '"' in stripped:
        raise ConfigurationError(
            f"The value of '{prefix}:' must not contain a double quote."
        )
    if any(character.isspace() for character in stripped):
        return f'{prefix}:"{stripped}"'
    return f"{prefix}:{stripped}"


def date_range(
    field: str,
    start: date | datetime | None = None,
    end: date | datetime | None = None,
) -> str:
    """Return ``field:[START TO END]`` with 12-digit GMT stamps.

    A ``date`` bound becomes midnight (``0000``) for ``start`` and ``2359``
    for ``end`` of that day; a ``datetime`` bound is converted to UTC; a
    naive ``datetime`` is read as GMT. A missing bound is filled with a
    concrete date the API accepts (arXiv's start, or 2099-12-31), because
    arXiv answers HTTP 500 for an open ``*`` bound.
    """
    return f"{field}:[{_stamp_of(start, end=False)} TO {_stamp_of(end, end=True)}]"


def combine(*clauses: str, operator: str = "AND") -> str:
    """Join query clauses with ``operator`` between them.

    ``operator`` is one of ``AND``, ``OR``, or ``ANDNOT``. Raises
    :class:`ConfigurationError` for another operator or an empty clause
    list.
    """
    if operator not in OPERATORS:
        raise ConfigurationError(
            f"operator must be one of {list(OPERATORS)}, got {operator!r}."
        )
    if not clauses:
        raise ConfigurationError("combine() needs at least one clause.")
    return f" {operator} ".join(clauses)


#: Low bound sent in place of a missing start: before the first arXiv
#: paper (1991-08-14).
_OPEN_START = "199101010000"

#: High bound sent in place of a missing end.
_OPEN_END = "209912312359"


def _stamp_of(value: date | datetime | None, *, end: bool) -> str:
    """Return the stamp of one bound, or the open-range fill value."""
    if value is None:
        return _OPEN_END if end else _OPEN_START
    if isinstance(value, datetime):
        moment = value.astimezone(UTC) if value.tzinfo else value
        return moment.strftime(_STAMP)
    return f"{value:%Y%m%d}{'2359' if end else '0000'}"


__all__ = ["OPERATORS", "clause", "combine", "date_range"]
