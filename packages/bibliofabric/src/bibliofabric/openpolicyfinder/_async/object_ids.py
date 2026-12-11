"""Client for the CSV ``/object_ids`` route.

The route answers one CSV page of ``id,date_modified`` rows for an item
type, with the same ``limit``, ``offset``, and ``search_after`` paging as
``/retrieve`` but no total: deeper harvests walk by the id of the last row.
"""

import csv
import logging
from collections.abc import AsyncIterator, Mapping
from typing import Any

from bibliofabric import attached_request, validate_model
from bibliofabric.exceptions import ConfigurationError

from ..dialect import (
    ITEM_TYPES,
    MAX_OFFSET_RECORDS,
    OBJECT_IDS_MAX_PAGE_SIZE,
    OBJECT_IDS_PATH,
)
from ..models import ObjectIdEntry

logger = logging.getLogger(__name__)


def _check_item_type(item_type: str) -> None:
    if item_type not in ITEM_TYPES:
        raise ConfigurationError(
            f"item-type must be one of {sorted(ITEM_TYPES)}, got {item_type!r}."
        )


def _check_limit(limit: int | None) -> int:
    if limit is not None and not 1 <= limit <= OBJECT_IDS_MAX_PAGE_SIZE:
        raise ConfigurationError(
            f"limit must be between 1 and {OBJECT_IDS_MAX_PAGE_SIZE}, got {limit}."
        )
    return limit if limit is not None else OBJECT_IDS_MAX_PAGE_SIZE


def _check_offset(offset: int | None, limit: int) -> None:
    if offset is None:
        return
    if offset < 0:
        raise ConfigurationError(f"offset must be >= 0, got {offset}.")
    if offset * limit >= MAX_OFFSET_RECORDS:
        raise ConfigurationError(
            f"Position paging stops at record {MAX_OFFSET_RECORDS}: offset="
            f"{offset} with limit={limit} starts past the window. Walk "
            "deeper pages with iterate() instead."
        )


def _parse_entries(response: Any) -> list[ObjectIdEntry]:
    """Validate one CSV page into id entries, blank lines dropped."""
    entries: list[ObjectIdEntry] = []
    for row in csv.reader(response.text.splitlines()):
        if not row or not any(cell.strip() for cell in row):
            continue
        data = {"id": row[0]}
        if len(row) > 1:
            data["date_modified"] = row[1]
        entries.append(
            validate_model(
                ObjectIdEntry,
                data,
                request=attached_request(response),
                response=response,
            )
        )
    return entries


class ObjectIdsResource:
    """The CSV id directory of every item type.

    The rows carry only the numeric id and the last-modified date; fetch
    full records through the item-type resources.
    """

    path = OBJECT_IDS_PATH

    def __init__(self, client: Any) -> None:
        self._client = client

    async def entries(
        self,
        item_type: str,
        *,
        limit: int | None = None,
        offset: int | None = None,
        search_after: str | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> list[ObjectIdEntry]:
        """Fetch one page of id entries.

        ``limit`` defaults to the 5000 rows the API serves per page, and the
        effective value is always sent, so the offset window is checked
        against the limit the route actually uses. ``search_after`` takes
        the id of the last row of the previous page.
        """
        _check_item_type(item_type)
        effective_limit = _check_limit(limit)
        _check_offset(offset, effective_limit)
        query_params: dict[str, Any] = {
            "item-type": item_type,
            "limit": effective_limit,
        }
        if offset is not None:
            query_params["offset"] = offset
        if search_after is not None:
            query_params["search_after"] = search_after
        if params is not None:
            query_params.update(params)
        response = await self._client.request("GET", self.path, params=query_params)
        entries = _parse_entries(response)
        logger.debug(
            "%s returned %d id entries for %s.", self.path, len(entries), item_type
        )
        return entries

    async def iterate(
        self,
        item_type: str,
        *,
        limit: int | None = None,
        search_after: str | None = None,
        params: Mapping[str, Any] | None = None,
    ) -> AsyncIterator[ObjectIdEntry]:
        """Yield every id entry of the item type, paging by last id.

        The walk ends when a page comes back short or empty, which is how
        the CSV route signals exhaustion.
        """
        after = search_after
        while True:
            entries = await self.entries(
                item_type, limit=limit, search_after=after, params=params
            )
            if not entries:
                return
            for entry in entries:  # noqa: UP028 (the sync twin is a plain generator, where `yield from` is valid)
                yield entry
            if limit is not None and len(entries) < limit:
                return
            next_after = str(entries[-1].id)
            if next_after == after:
                return
            after = next_after


__all__ = ["ObjectIdsResource"]
