"""Zenodo implementation of bibliofabric's ``ResponseUnwrapper`` protocol.

Zenodo search envelopes look like ``{"hits": {"hits": [...], "total": 97},
"links": {...}, "aggregations": {...}}``; single-record routes answer the
record itself. Zenodo pages by page number only, so ``next_cursor`` is
always ``None``.
"""

from typing import Any

from bibliofabric.exceptions import APIError
from bibliofabric.unwrap import require_list


class ZenodoUnwrapper:
    """Extracts results, totals, and metadata from Zenodo JSON."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the ``hits.hits`` records that are objects, in order.

        A Zenodo search answer always carries ``hits.hits``, even when it
        is empty; a body without the key is a malformed answer and raises
        :class:`APIError` instead of reading as an empty page.
        """
        return require_list(body, "Zenodo", "hits", "hits")

    def item(self, body: Any) -> dict[str, Any]:
        """Return the record itself; Zenodo single routes are unwrapped.

        A body that is not a JSON object is an upstream error, so this
        raises :class:`APIError` instead of returning an empty record that
        would validate into an all-``None`` model. Resource clients check
        the body themselves first, so their errors carry the response.
        """
        if not isinstance(body, dict):
            raise APIError(
                f"The route answered {type(body).__name__} instead of a JSON object."
            )
        return body

    def total(self, body: Any) -> int | None:
        """Return ``hits.total``, or ``None`` when absent."""
        hits = body.get("hits") if isinstance(body, dict) else None
        total = hits.get("total") if isinstance(hits, dict) else None
        if isinstance(total, int) and not isinstance(total, bool):
            return total
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; Zenodo pages by page number only."""
        del body
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope minus the results (``aggregations``, ``links``, ``page``, ``sortBy``)."""
        if not isinstance(body, dict):
            return {}
        return {key: value for key, value in body.items() if key != "hits"}


__all__ = ["ZenodoUnwrapper"]
