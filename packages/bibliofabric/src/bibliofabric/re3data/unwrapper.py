"""bibliofabric ``ResponseUnwrapper`` for the re3data v40 XML bodies.

The client parses each XML body with :mod:`bibliofabric.re3data.record`
first; this unwrapper then reads the dict. The list route has no total
element and no paging, so ``total()`` and ``next_cursor()`` return ``None``.
A body that is not a repositories document raises ``APIError`` instead of
reading as an empty list, because a broken answer must not look like a
search without matches.
"""

from typing import Any

from bibliofabric.exceptions import APIError


class Re3dataUnwrapper:
    """Extracts summary records and the detail record from parsed XML."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the summary dicts of the list route, in document order.

        Raises:
            APIError: The body is not a repositories document, or one
                entry is not a repository record.
        """
        if not isinstance(body, dict) or not isinstance(body.get("repositories"), list):
            raise APIError(
                f"Expected a repositories document, got {type(body).__name__}."
            )
        records = body["repositories"]
        for index, record in enumerate(records):
            if not isinstance(record, dict):
                raise APIError(f"Entry {index} of the repository list is not a record.")
        return list(records)

    def item(self, body: Any) -> dict[str, Any]:
        """Return the detail record, or the one entry of a list body.

        Raises:
            APIError: The body is not a record, or a list body carries no
                entry.
        """
        if isinstance(body, dict) and "repositories" in body:
            results = self.results(body)
            if not results:
                raise APIError("The repositories answer carries no entry.")
            return results[0]
        if not isinstance(body, dict):
            raise APIError(f"Expected a repository record, got {type(body).__name__}.")
        return body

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
