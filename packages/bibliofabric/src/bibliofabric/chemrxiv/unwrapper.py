"""Unwrappers for the JSON envelopes of the ChemRxiv API.

The ``/items`` routes answer ``{"totalCount": N, "itemHits": [{"item":
{...}}]}``. The listing routes (``/categories``, ``/subjects``,
``/licenses``) answer ``{"totalCount": N, "<key>": [...]}`` with one
record list under their own key.
"""

from typing import Any


class ChemRxivUnwrapper:
    """Extracts records, totals, and metadata from ``/items`` envelopes."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the ``item`` records of ``itemHits``, in order."""
        hits = body.get("itemHits") if isinstance(body, dict) else None
        if not isinstance(hits, list):
            return []
        return [
            hit["item"]
            for hit in hits
            if isinstance(hit, dict) and isinstance(hit.get("item"), dict)
        ]

    def item(self, body: Any) -> dict[str, Any]:
        """Return the record itself; the single-item routes are unwrapped."""
        return body if isinstance(body, dict) else {}

    def total(self, body: Any) -> int | None:
        """Return ``totalCount``, or ``None`` when absent."""
        total = body.get("totalCount") if isinstance(body, dict) else None
        if isinstance(total, int) and not isinstance(total, bool):
            return total
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; the API pages by ``skip`` offset only."""
        del body
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope minus the records."""
        if not isinstance(body, dict):
            return {}
        return {key: value for key, value in body.items() if key != "itemHits"}


class ListUnwrapper:
    """Extracts records from a listing envelope keyed under one name."""

    def __init__(self, key: str) -> None:
        self._key = key

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the record list under the envelope key."""
        records = body.get(self._key) if isinstance(body, dict) else None
        if not isinstance(records, list):
            return []
        return [record for record in records if isinstance(record, dict)]

    def item(self, body: Any) -> dict[str, Any]:
        """Return the record itself."""
        return body if isinstance(body, dict) else {}

    def total(self, body: Any) -> int | None:
        """Return ``totalCount``, or ``None`` when absent."""
        return ChemRxivUnwrapper().total(body)

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; listing routes answer one unpaged list."""
        del body
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope minus the record list."""
        if not isinstance(body, dict):
            return {}
        return {key: value for key, value in body.items() if key != self._key}


__all__ = ["ChemRxivUnwrapper", "ListUnwrapper"]
