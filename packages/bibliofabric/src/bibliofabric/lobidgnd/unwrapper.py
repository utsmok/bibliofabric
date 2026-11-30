"""lobid-gnd implementation of bibliofabric's ``ResponseUnwrapper`` protocol.

The search envelope is a JSON-LD list: ``totalItems`` for the total,
``member`` for the records, and everything else (``aggregation`` facets,
``@context``, the echoed request URL) stays in ``meta``. The single-record
route ``/{id}.json`` answers the record itself. The API has no cursors;
``next_cursor`` is always ``None`` and iteration pages by offset.

This module does no I/O, so it lives outside ``_async/`` and has no sync
twin; both client variants import the same class.
"""

from typing import Any

_META_KEYS = frozenset({"member", "totalItems"})


class LobidGndUnwrapper:
    """Extracts results, totals, and metadata from lobid-gnd JSON."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the ``member`` records of a search envelope."""
        if not isinstance(body, dict):
            return []
        members = body.get("member")
        if not isinstance(members, list):
            return []
        return [record for record in members if isinstance(record, dict)]

    def item(self, body: Any) -> dict[str, Any]:
        """Return the record of a single-entity route (the body itself)."""
        return body if isinstance(body, dict) else {}

    def total(self, body: Any) -> int | None:
        """Return ``totalItems``, or ``None`` when absent."""
        total = body.get("totalItems") if isinstance(body, dict) else None
        if isinstance(total, int) and not isinstance(total, bool):
            return total
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; lobid-gnd pages by ``from``/``size``, not cursors."""
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope minus the records and the total.

        Keeps the ``aggregation`` facets and the echoed request URL.
        """
        if not isinstance(body, dict):
            return {}
        return {key: value for key, value in body.items() if key not in _META_KEYS}


__all__ = ["LobidGndUnwrapper"]
