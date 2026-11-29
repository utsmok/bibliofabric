"""Internal helpers shared by the ISSN resource modules."""

from collections.abc import Sequence

from bibliofabric.exceptions import ConfigurationError


def _sequence(values: Sequence[str] | None) -> Sequence[str]:
    """Return ``values`` as a sequence; a bare string counts as one value."""
    if values is None:
        return ()
    if isinstance(values, str):
        return (values,)
    return values


def parse_sort(
    sort: str | Sequence[str] | None,
    *,
    fields: Sequence[str],
    orders: Sequence[str],
    default_field: str | None = None,
    default_order: str | None = None,
) -> tuple[str | None, str | None]:
    """Split one ``sort`` value into its field and direction.

    ``sort`` reads ``"field"`` or ``"field:asc"``. A bare field falls back
    to ``default_order``; ``None`` falls back to both defaults. The Portal
    forms sort by one field, so a sequence may carry one value at most.
    """
    if sort is None:
        return default_field, default_order
    values = _sequence(sort)
    if len(values) != 1:
        raise ConfigurationError(
            f"sort takes one value of the form 'field' or 'field:asc', got {sort!r}."
        )
    value = values[0]
    field, _, order = value.partition(":")
    field = field.strip()
    if field not in fields:
        raise ConfigurationError(
            f"sort accepts {' / '.join(fields)} (optionally ':order' with "
            f"{' / '.join(orders)}), got {value!r}."
        )
    if not order:
        return field, default_order
    if order not in orders:
        raise ConfigurationError(
            f"the order of sort accepts {' / '.join(orders)}, got {value!r}."
        )
    return field, order
