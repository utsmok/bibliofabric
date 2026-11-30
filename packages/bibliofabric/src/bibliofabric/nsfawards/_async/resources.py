"""Shared base for the NSF award search resources.

The v1 search enforces a combined window: a request fails unless
``offset + rpp`` stays at or under 10,000. The framework checks the offset
alone, so this base adds the window check and validates ``sortKey``
values.
"""

from collections.abc import Mapping, Sequence
from typing import Any, override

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
    def _search_params(
        self,
        *,
        filters: BaseModel | Mapping[str, Any] | None,
        query: str | None = None,
        sort: str | Sequence[str] | None = None,
        select: Sequence[str] | None = None,
        page: int | None = None,
        page_size: int | None = None,
        cursor: str | None = None,
        params: Mapping[str, Any] | None,
    ) -> dict[str, Any]:
        """Build the query and enforce the ``offset + rpp`` window."""
        query_params = super()._search_params(
            filters=filters,
            query=query,
            sort=sort,
            select=select,
            page=page,
            page_size=page_size,
            cursor=cursor,
            params=params,
        )
        offset = query_params.get("offset")
        rpp = query_params.get("rpp")
        if (
            offset is not None
            and rpp is not None
            and offset + rpp > NSFAWARDS_MAX_WINDOW
        ):
            raise ConfigurationError(
                f"offset ({offset}) + rpp ({rpp}) exceeds the "
                f"{NSFAWARDS_MAX_WINDOW}-record window of the award search."
            )
        return query_params


__all__ = ["NsfAwardsResource"]
