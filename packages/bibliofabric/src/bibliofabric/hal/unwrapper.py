"""HAL implementation of bibliofabric's ``ResponseUnwrapper`` protocol.

Every HAL route answers a Solr envelope: the records live in
``response.docs``, the total in ``response.numFound``, and the cursor in the
top-level ``nextCursorMark`` (sent only for ``cursorMark`` requests; it
repeats unchanged when the result set is exhausted). Extra top-level keys,
``facet_counts`` for example, come back through ``meta()``.

An upstream error reaches the client as HTTP 200 with ``{"error": ...}``;
every accessor raises :class:`APIError` for that body instead of reporting
an empty result.

This module does no I/O, so it lives outside ``_async/`` and has no sync
twin; both client variants import the same class.
"""

from typing import Any

from bibliofabric.exceptions import APIError
from bibliofabric.unwrap import require_list


def _error_message(body: dict[str, Any]) -> str | None:
    """Return the message of a Solr error body, or ``None`` when not one."""
    error = body.get("error")
    if isinstance(error, dict):
        message = error.get("msg")
        if isinstance(message, str):
            return message
    return None


class HalUnwrapper:
    """Extracts results, totals, cursors, and metadata from HAL JSON."""

    def _check_error(self, body: Any) -> None:
        message = _error_message(body) if isinstance(body, dict) else None
        if message is not None:
            raise APIError(f"HAL answered an error envelope: {message}", body=body)

    def _response(self, body: Any) -> dict[str, Any]:
        self._check_error(body)
        response = body.get("response") if isinstance(body, dict) else None
        if isinstance(response, dict):
            return response
        return {}

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the documents of ``response.docs``, in order.

        A HAL search answer always carries ``response.docs``, even when it
        is empty; a body without the key is a malformed answer and raises
        :class:`APIError` instead of reading as an empty page.
        """
        return require_list(self._response(body), "HAL", "docs")

    def item(self, body: Any) -> dict[str, Any]:
        """Return the first document of the response, or ``{}`` when empty."""
        records = self.results(body)
        return records[0] if records else {}

    def total(self, body: Any) -> int | None:
        """Return ``response.numFound``, or ``None`` when absent."""
        total = self._response(body).get("numFound")
        if isinstance(total, int) and not isinstance(total, bool):
            return total
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``nextCursorMark`` when the body carries one."""
        self._check_error(body)
        cursor = body.get("nextCursorMark") if isinstance(body, dict) else None
        return cursor if isinstance(cursor, str) else None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope minus ``response`` and ``nextCursorMark``."""
        self._check_error(body)
        if not isinstance(body, dict):
            return {}
        return {
            key: value
            for key, value in body.items()
            if key not in {"response", "nextCursorMark"}
        }


__all__ = ["HalUnwrapper"]
