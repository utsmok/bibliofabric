"""Resource base shared by the NASA ADS resources.

The search API speaks Solr: ``sort`` is one ``<field> <asc|desc>`` string
(a space, not a colon) and filters travel as repeatable ``fq`` parameters,
each a ``field:value`` query with the same syntax as ``q``.
"""

import re
from collections.abc import Mapping, Sequence
from typing import Any, override

from pydantic import BaseModel

from bibliofabric import ConfigurationError, Resource

_SORT_DIRECTIONS = frozenset({"asc", "desc"})


def _sort_string(sort: str | Sequence[str]) -> str:
    """Normalize one sort request into the ``field direction`` grammar.

    Accepts ``"date desc"``, ``"date:desc"``, and a bare ``"date"`` (which
    becomes ``"date asc"``); a sequence joins its entries with ``", "``.
    """
    raw_entries = [sort] if isinstance(sort, str) else list(sort)
    entries = [part.strip() for raw in raw_entries for part in raw.split(",")]
    normalized: list[str] = []
    for entry in entries:
        field, separator, direction = entry.partition(":" if ":" in entry else " ")
        field = field.strip()
        direction = direction.strip().lower() if separator else ""
        if not field:
            raise ConfigurationError(
                f"Invalid sort entry {entry!r}; the ADS sort grammar is "
                "'<field> <asc|desc>'."
            )
        if not separator:
            direction = "asc"
        elif direction not in _SORT_DIRECTIONS:
            raise ConfigurationError(
                f"Invalid sort direction in {entry!r}; use 'asc' or 'desc'."
            )
        normalized.append(f"{field} {direction}")
    return ", ".join(normalized)


def _fq_entries(filters: BaseModel | Mapping[str, Any] | None) -> list[str]:
    """Serialize filter criteria into Solr ``fq`` query strings."""
    if filters is None:
        return []
    criteria = (
        filters.model_dump(exclude_none=True, by_alias=True)
        if isinstance(filters, BaseModel)
        else {key: value for key, value in filters.items() if value is not None}
    )
    entries: list[str] = []
    for key, value in criteria.items():
        if isinstance(value, str | int | float | bool):
            entries.append(f"{key}:{_fq_value(value)}")
        else:
            items = [_fq_value(item) for item in value]
            if not items:
                continue
            joined = " OR ".join(items)
            entries.append(f"{key}:({joined})")
    return entries


_BARE_RANGE = re.compile(r"^(\S+)\s+TO\s+(\S+)$")


def _fq_value(value: Any) -> str:
    """Stringify one filter value for use inside an ``fq`` query.

    A bare ``A TO B`` range becomes ``[A TO B]``: Solr rejects the bare
    form. A value that already carries brackets, braces, or quotes passes
    through unchanged.
    """
    if isinstance(value, bool):
        return str(value).lower()
    text = str(value)
    stripped = text.strip()
    if stripped.startswith(("[", "{", "'", '"')):
        return text
    match = _BARE_RANGE.match(stripped)
    if match:
        return f"[{match.group(1)} TO {match.group(2)}]"
    return text


class NasAdsResource[E: BaseModel](Resource[E]):
    """Base client for NASA ADS resources: Solr sort and ``fq`` grammar."""

    @override
    def _format_sort(self, sort: str | Sequence[str]) -> dict[str, str]:
        """Send ``sort`` as one ``<field> <asc|desc>`` string."""
        if self.dialect.sort_param is None:
            return {}
        return {self.dialect.sort_param: _sort_string(sort)}

    @override
    def _build_filter_params(
        self, filters: BaseModel | Mapping[str, Any] | None
    ) -> dict[str, Any]:
        """Serialize criteria as repeatable ``fq`` query strings."""
        entries = _fq_entries(filters)
        return {"fq": entries} if entries else {}


__all__ = ["NasAdsResource"]
