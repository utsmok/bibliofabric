"""RAiD Federation API implementation of bibliofabric's ``ResponseUnwrapper`` protocol.

The paged routes answer ``{"raids": [...], "totalCount": 635,
"pageInfo": {...}, "sources": {...}}``; the single-RAiD route answers the
record itself. Errors travel as HTTP 400, 404, and 500 with an
``{"error": ..., "message": ...}`` body, which the core maps from the
status before the unwrapper runs.
"""

from typing import Any

from bibliofabric.exceptions import APIError


class RaidUnwrapper:
    """Extracts results, totals, cursors, and metadata from RAiD JSON."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the ``raids`` of a search or prefix-listing envelope.

        Raises:
            APIError: The body has no ``raids`` list.
        """
        raids = self._object(body).get("raids")
        if not isinstance(raids, list):
            raise APIError("RAiD answer has no raids list", body=body)
        return raids

    def item(self, body: Any) -> dict[str, Any]:
        """Return the record itself; the single-RAiD route is unwrapped.

        Raises:
            APIError: The body is not a JSON object.
        """
        return self._object(body)

    def total(self, body: Any) -> int | None:
        """Return ``totalCount``, or ``None`` when absent."""
        total = self._object(body).get("totalCount")
        if isinstance(total, int) and not isinstance(total, bool):
            return total
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``pageInfo.endCursor``, or ``None`` on the last page."""
        page_info = self._object(body).get("pageInfo")
        if not isinstance(page_info, dict):
            return None
        if page_info.get("hasNextPage") is False:
            return None
        cursor = page_info.get("endCursor")
        return cursor if isinstance(cursor, str) and cursor else None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return ``sources`` and ``pageInfo``: dataset coverage and paging state."""
        envelope = self._object(body)
        meta: dict[str, Any] = {}
        sources = envelope.get("sources")
        if isinstance(sources, dict):
            meta["sources"] = sources
        page_info = envelope.get("pageInfo")
        if isinstance(page_info, dict):
            meta["pageInfo"] = page_info
        return meta

    @staticmethod
    def _object(body: Any) -> dict[str, Any]:
        """Return ``body`` as the JSON object of a RAiD answer.

        Raises:
            APIError: The body is not a JSON object.
        """
        if not isinstance(body, dict):
            raise APIError(
                f"RAiD answer is not a JSON object but {type(body).__name__}",
                body=body,
            )
        return body


__all__ = ["RaidUnwrapper"]
