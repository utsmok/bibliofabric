"""bibliofabric ``ResponseUnwrapper`` for the re3data v40 XML bodies.

The client parses each XML body with :mod:`bibliofabric.re3data.record`
first; this unwrapper then reads the dict. The list route has no total
element and no paging, so ``total()`` and ``next_cursor()`` return ``None``.
"""

from typing import Any


class Re3dataUnwrapper:
    """Extracts summary records and the detail record from parsed XML."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the summary dicts of the list route, in document order."""
        repositories = body.get("repositories") if isinstance(body, dict) else None
        if not isinstance(repositories, list):
            return []
        return [record for record in repositories if isinstance(record, dict)]

    def item(self, body: Any) -> dict[str, Any]:
        """Return the detail record, or the first list entry as a fallback."""
        if isinstance(body, dict) and "repositories" in body:
            results = self.results(body)
            return results[0] if results else {}
        return body if isinstance(body, dict) else {}

    def total(self, body: Any) -> int | None:
        """Return ``None``; the XML carries no total element."""
        del body
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; every matching repository arrives in one response."""
        del body
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope minus the record list; empty for the detail."""
        if isinstance(body, dict) and "repositories" in body:
            return {key: value for key, value in body.items() if key != "repositories"}
        return {}


__all__ = ["Re3dataUnwrapper"]
