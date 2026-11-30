"""CORE implementation of bibliofabric's ``ResponseUnwrapper`` protocol.

CORE search envelopes look like ``{"totalHits": ..., "limit": ...,
"offset": ..., "results": [...]}``. The published OpenAPI document spells the
total ``total_hits`` and the search id ``search_id``, while recorded
production responses answer camelCase, so the unwrapper reads both spellings.
CORE pages by ``offset`` and ``limit``; the response carries no cursor.
"""

from typing import Any


class CoreUnwrapper:
    """Extracts results, totals, and metadata from CORE JSON envelopes."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the list of result records in a search response."""
        if not isinstance(body, dict):
            return []
        results = body.get("results")
        return results if isinstance(results, list) else []

    def item(self, body: Any) -> dict[str, Any]:
        """Return the record itself; CORE single routes are unwrapped."""
        return body

    def total(self, body: Any) -> int | None:
        """Return ``totalHits`` (or the spec's ``total_hits``), or ``None``."""
        if not isinstance(body, dict):
            return None
        for key in ("totalHits", "total_hits"):
            value = body.get(key)
            if value is not None:
                try:
                    return int(value)
                except (TypeError, ValueError):
                    return None
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; CORE search pages by offset, not by cursor."""
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope minus ``results`` for :attr:`Page.meta`."""
        if not isinstance(body, dict):
            return {}
        return {key: value for key, value in body.items() if key != "results"}


__all__ = ["CoreUnwrapper"]
