"""Unwrapper for the NASA ADS search responses.

Every search answer is one JSON object with the Solr envelope:
``responseHeader`` (``status``, ``QTime``, echoed ``params``), and
``response`` with ``numFound``, ``start``, the ``docs`` array, and, on
cursor-paged searches, ``nextCursorMark``. Highlighted snippets arrive in a
top-level ``highlighting`` object keyed by the internal record id.
"""

from typing import Any


class NasAdsUnwrapper:
    """Read records, totals, cursors, and metadata out of a Solr envelope."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the records of the ``response.docs`` array, in order."""
        response = self._response(body)
        docs = response.get("docs")
        if not isinstance(docs, list):
            return []
        return [item for item in docs if isinstance(item, dict)]

    def item(self, body: Any) -> dict[str, Any]:
        """Return the first record of the ``response.docs`` array, or ``{}``.

        The search API has no single-record route, so this only fires for
        callers that hand an answer body to a model directly.
        """
        docs = self.results(body)
        return docs[0] if docs else {}

    def total(self, body: Any) -> int | None:
        """Return ``response.numFound`` when it is an integer."""
        num_found = self._response(body).get("numFound")
        if isinstance(num_found, int) and not isinstance(num_found, bool):
            return num_found
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``nextCursorMark`` from the top-level envelope, or ``None``.

        Live Solr returns ``nextCursorMark`` at the top level of the JSON
        response; falls back to ``response.nextCursorMark`` if absent.
        Absent means the search did not page by ``cursorMark``; exhaustion
        itself is reported by the cursor repeating, which the paging code
        compares against the sent cursor.
        """
        cursor = body.get("nextCursorMark") if isinstance(body, dict) else None
        if cursor is None:
            cursor = self._response(body).get("nextCursorMark")
        return None if cursor is None else str(cursor)

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope minus ``response.docs``.

        ``numFound``, ``start``, and ``nextCursorMark`` are flattened to the
        top level next to ``responseHeader`` and ``highlighting``.
        """
        if not isinstance(body, dict):
            return {}
        merged = {key: value for key, value in body.items() if key != "response"}
        response = self._response(body)
        merged.update({key: value for key, value in response.items() if key != "docs"})
        return merged

    @staticmethod
    def _response(body: Any) -> dict[str, Any]:
        response = body.get("response") if isinstance(body, dict) else None
        return response if isinstance(response, dict) else {}


__all__ = ["NasAdsUnwrapper"]
