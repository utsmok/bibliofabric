"""Reader for the Open Library JSON envelopes.

Three shapes come back from the read API:

- Search routes (``/search.json``, ``/search/authors.json``,
  ``/search/subjects.json``) wrap records in ``docs`` and report the total
  as ``numFound`` (the same number repeats as ``num_found``).
- List routes (``/works/{id}/editions.json``, ``/authors/{id}/works.json``,
  and the works of a subject) wrap records in ``entries`` and report the
  total as ``size``.
- Every single-record route returns the record itself, no envelope.

One unwrapper handles all three by reading the body shape. A body of
another shape raises :class:`APIError`.
"""

from typing import Any

from bibliofabric.exceptions import APIError


class OpenLibraryUnwrapper:
    """Extracts records, totals, and metadata from Open Library JSON."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the ``docs`` or ``entries`` records of a list body.

        Raises:
            APIError: The body is not a JSON object or carries neither list.
        """
        envelope = self._object(body)
        for key in ("docs", "entries"):
            records = envelope.get(key)
            if isinstance(records, list):
                return records
        raise APIError("Open Library answer has no docs or entries list", body=body)

    def item(self, body: Any) -> dict[str, Any]:
        """Return the record itself; Open Library single routes are unwrapped.

        Raises:
            APIError: The body is not a JSON object.
        """
        return self._object(body)

    def total(self, body: Any) -> int | None:
        """Return ``numFound``/``num_found`` or ``size``, or ``None``."""
        envelope = self._object(body)
        for key in ("numFound", "num_found", "size"):
            total = envelope.get(key)
            if isinstance(total, int) and not isinstance(total, bool):
                return total
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; Open Library pages by page number only."""
        del body
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope minus the records (``q``, ``start``, ``offset``, ``links``)."""
        envelope = self._object(body)
        return {
            key: value
            for key, value in envelope.items()
            if key not in ("docs", "entries")
        }

    @staticmethod
    def _object(body: Any) -> dict[str, Any]:
        """Return ``body`` as the JSON object of an Open Library answer.

        Raises:
            APIError: The body is not a JSON object.
        """
        if not isinstance(body, dict):
            raise APIError(
                f"Open Library answer is not a JSON object but {type(body).__name__}",
                body=body,
            )
        return body


__all__ = ["OpenLibraryUnwrapper"]
