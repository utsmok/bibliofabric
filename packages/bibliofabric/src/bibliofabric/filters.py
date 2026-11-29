"""Shared filter serialization and filter value types.

``serialize_filter_params`` converts filter criteria into query parameters
with one behavior for every client: booleans become lowercase ``"true"``/
``"false"``, sequences join with commas (the common ``OR`` encoding),
``None`` entries are dropped, and other scalars stringify. Clients with a
special grammar (a single structured ``filter`` parameter) override
``Resource._build_filter_params`` on top of it.
"""

from collections.abc import Mapping, Sequence
from typing import Any, TypeAlias

from pydantic import BaseModel

StrFilter: TypeAlias = str | Sequence[str] | None
"""Free-text-ish filter: one value or a comma-joined sequence."""

IntFilter: TypeAlias = int | str | Sequence[int | str] | None
"""Numeric filter that also accepts range strings (``">100"``)."""

FloatFilter: TypeAlias = float | int | str | Sequence[float | int | str] | None
"""Floating-point filter that also accepts range strings."""

IdFilter: TypeAlias = str | int | Sequence[str | int] | None
"""Identifier filter: one id or several."""

FilterValue: TypeAlias = str | int | float | bool | Sequence[str | int | float] | None
"""One filter criterion of any supported shape."""

Filters: TypeAlias = BaseModel | Mapping[str, FilterValue] | None
"""What the ``filters`` parameter of a search accepts."""


def serialize_filter_params(
    filters: BaseModel | Mapping[str, Any] | None,
) -> dict[str, str]:
    """Convert filter criteria into query parameters.

    Pydantic models dump excluding ``None`` fields and using their aliases;
    plain mappings skip ``None`` entries. Each remaining criterion becomes
    its own parameter: booleans lowercase, sequences comma-joined, other
    values stringified.
    """
    if filters is None:
        return {}
    if isinstance(filters, BaseModel):
        dumped = filters.model_dump(exclude_none=True, by_alias=True)
    else:
        dumped = {key: value for key, value in filters.items() if value is not None}
    params: dict[str, str] = {}
    for key, value in dumped.items():
        if isinstance(value, bool):
            params[str(key)] = str(value).lower()
        elif isinstance(value, str):
            params[str(key)] = value
        elif isinstance(value, Sequence) and not isinstance(value, bytes):
            values = list(value)
            if values:
                params[str(key)] = ",".join(str(item) for item in values)
        else:
            params[str(key)] = str(value)
    return params


__all__ = [
    "FilterValue",
    "Filters",
    "FloatFilter",
    "IdFilter",
    "IntFilter",
    "StrFilter",
    "serialize_filter_params",
]
