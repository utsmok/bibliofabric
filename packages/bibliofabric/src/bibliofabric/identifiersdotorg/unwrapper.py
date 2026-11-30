"""Unwrapper for the registry API's HAL pages.

Collection answers look like ``{"_embedded": {"namespaces": [...]},
"_links": {...}, "page": {"size": 20, "totalElements": 869,
"totalPages": 435, "number": 0}}``. Some search routes answer without the
``page`` block (they return everything at once), and Spring omits
``_embedded`` entirely when a page is empty. Single records are bare
objects. Paging walks page numbers, so there is no cursor.
"""

from typing import Any


class IdorgUnwrapper:
    """Extracts records, totals, and metadata from registry HAL bodies."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the records under ``_embedded``, in order.

        The registry puts one relation key per route (``namespaces``,
        ``resources``, ``institutions``, or ``locations``); every list in
        the block is collected, so the key name does not matter.
        """
        embedded = body.get("_embedded") if isinstance(body, dict) else None
        if not isinstance(embedded, dict):
            return []
        records: list[dict[str, Any]] = []
        for value in embedded.values():
            if isinstance(value, list):
                records.extend(item for item in value if isinstance(item, dict))
        return records

    def item(self, body: Any) -> dict[str, Any]:
        """Return the record itself; registry single records are unwrapped."""
        return body if isinstance(body, dict) else {}

    def total(self, body: Any) -> int | None:
        """Return ``page.totalElements``, or ``None`` on unpaged answers."""
        page = body.get("page") if isinstance(body, dict) else None
        if isinstance(page, dict):
            total = page.get("totalElements")
            if isinstance(total, int) and not isinstance(total, bool):
                return total
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; the registry pages by page number only."""
        del body
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope minus the records: ``_links`` and ``page``."""
        if not isinstance(body, dict):
            return {}
        return {key: value for key, value in body.items() if key != "_embedded"}


__all__ = ["IdorgUnwrapper"]
