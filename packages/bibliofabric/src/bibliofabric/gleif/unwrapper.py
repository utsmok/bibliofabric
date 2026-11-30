"""Unwrapper for the GLEIF JSON:API envelopes.

The GLEIF API pages by ``page[number]`` only; a ``page[cursor]`` parameter
crashes the service with HTTP 500. The unwrapper therefore reads totals
from ``meta.pagination.total`` and reports no cursor, so the framework
walks numbered pages. ``meta`` carries the ``goldenCopy.publishDate``
alongside the pagination block.
"""

from typing import Any, override

from bibliofabric.unwrap import JsonApiUnwrapper


class GleifUnwrapper(JsonApiUnwrapper):
    """Read a GLEIF JSON:API envelope: ``data`` and ``meta.pagination``."""

    def __init__(self) -> None:
        super().__init__(cursor_param="page[cursor]")

    @override
    def total(self, body: Any) -> int | None:
        """Return ``meta.pagination.total`` when it is an integer."""
        if not isinstance(body, dict):
            return None
        meta = body.get("meta")
        if not isinstance(meta, dict):
            return None
        pagination = meta.get("pagination")
        if not isinstance(pagination, dict):
            return None
        total = pagination.get("total")
        if isinstance(total, int) and not isinstance(total, bool):
            return total
        return None

    @override
    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; the API pages by number and has no cursors."""
        del body
        return None


__all__ = ["GleifUnwrapper"]
