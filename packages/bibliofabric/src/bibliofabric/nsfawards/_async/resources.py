"""Shared base for the NSF award search resources.

The v1 search enforces a combined window: a request fails unless
``offset + rpp`` stays at or under 10,000. The dialect declares that
window as ``QueryDialect.window_cap``, and this base gives it the
upstream message and validates ``sortKey`` values.
"""

from collections.abc import Sequence
from typing import override

from pydantic import BaseModel

from bibliofabric import ConfigurationError, Resource

from ..dialect import NSFAWARDS_MAX_WINDOW, SORT_FIELDS


class NsfAwardsResource[E: BaseModel](Resource[E]):
    """Base client for NSF award search resources."""

    @override
    def _format_sort(self, sort: str | Sequence[str]) -> dict[str, str]:
        """Map ``sort`` to ``sortKey``, ignoring the direction suffix.

        The API controls the direction itself, so ``startDate`` sorts
        descending and every other field ascending no matter what the
        caller appends.
        """
        if isinstance(sort, str):
            sort = (sort,)
        if len(sort) != 1:
            raise ConfigurationError(
                f"{type(self).__name__} accepts one sort field, got {list(sort)!r}."
            )
        field = sort[0].split(":")[0]
        if field not in SORT_FIELDS:
            fields = ", ".join(sorted(SORT_FIELDS))
            raise ConfigurationError(
                f"Unknown sort field {field!r}; sortKey accepts: {fields}."
            )
        return {"sortKey": field}

    @override
    def _window_violation(self, offset: int, size: int) -> str | None:
        """Return the cap message when ``offset + rpp`` passes the window.

        The v1 search fails a request whose ``offset + rpp`` exceeds
        10,000, so the whole window is checked, not the start offset alone.
        An explicit ``search(page=...)`` past the cap raises;
        ``iterate()`` and ``collect()`` stop cleanly with a warning before
        the failing page.
        """
        if offset + size > NSFAWARDS_MAX_WINDOW:
            return (
                f"offset ({offset}) + rpp ({size}) exceeds the "
                f"{NSFAWARDS_MAX_WINDOW}-record window of the award search."
            )
        return None


__all__ = ["NsfAwardsResource"]
