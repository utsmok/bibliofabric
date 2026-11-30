"""Mir@bel implementation of bibliofabric's ``ResponseUnwrapper`` protocol.

Every Mir@bel answer is a bare JSON array (the list routes) or a bare JSON
object (the detail routes). There is no envelope: no total, no page
metadata, and no cursor.
"""

from typing import Any


class MirabelUnwrapper:
    """Extracts records from bare Mir@bel JSON bodies."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the records of a list answer, in order."""
        if not isinstance(body, list):
            return []
        return [item for item in body if isinstance(item, dict)]

    def item(self, body: Any) -> dict[str, Any]:
        """Return the record itself; Mir@bel detail answers are unwrapped."""
        return body if isinstance(body, dict) else {}

    def total(self, body: Any) -> int | None:
        """Return ``None``; Mir@bel reports no matched-total anywhere."""
        del body
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; paging runs on the ``offset`` parameter."""
        del body
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return ``{}``; there is no envelope to carry."""
        del body
        return {}


__all__ = ["MirabelUnwrapper"]
