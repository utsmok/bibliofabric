"""INSPIRE-HEP implementation of bibliofabric's ``ResponseUnwrapper`` protocol.

INSPIRE search envelopes look like ``{"hits": {"hits": [...], "total": N},
"links": {...}}``; single-record routes answer the record itself. INSPIRE
pages by page number only, so ``next_cursor`` is always ``None``.
"""

from typing import Any

from bibliofabric.exceptions import APIError


class InspireHepUnwrapper:
    """Extracts results, totals, and metadata from INSPIRE JSON."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the ``hits.hits`` records that are objects, in order."""
        hits = body.get("hits") if isinstance(body, dict) else None
        records = hits.get("hits") if isinstance(hits, dict) else None
        if not isinstance(records, list):
            return []
        return [record for record in records if isinstance(record, dict)]

    def item(self, body: Any) -> dict[str, Any]:
        """Return the record itself; INSPIRE single routes are unwrapped.

        A body that is not a JSON object is an upstream error, so this
        raises :class:`APIError` instead of returning an empty record that
        would validate into an all-``None`` model.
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
        """Return ``None``; INSPIRE pages by page number only."""
        del body
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope minus the results (``links``, ``sort_options``).

        ``links`` carries the ``next`` page URL and the alternative format
        URLs of the search.
        """
        if not isinstance(body, dict):
            return {}
        return {key: value for key, value in body.items() if key != "hits"}


__all__ = ["InspireHepUnwrapper"]
