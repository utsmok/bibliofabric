"""Reader for the JSON envelope of the PubTator 3 search route.

``/search/`` answers ``{"results": [...], "facets": {...}, "page_size": 10,
"current": 1, "count": 23295, "total_pages": 2330}``. This module does no
I/O, so it lives outside ``_async/`` and has no sync twin; both client
variants import the same class.
"""

from typing import Any

from bibliofabric.unwrap import require_list

_EXCLUDED_FROM_META = {"results", "count"}


class PubtatorUnwrapper:
    """Extracts results, totals, and metadata from the search envelope.

    ``/search/`` reports its hit count in ``count`` and pages by number, so
    there is no cursor. A body without a ``results`` list raises
    :class:`bibliofabric.exceptions.APIError` instead of reading as an empty
    page.
    """

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the raw search hits of the envelope, in upstream order."""
        return require_list(body, "PubTator 3 search", "results")

    def item(self, body: Any) -> dict[str, Any]:
        """Return the single search hit, or ``{}`` when there is none."""
        records = self.results(body)
        return records[0] if len(records) == 1 else {}

    def total(self, body: Any) -> int | None:
        """Return the ``count`` hit count, or ``None`` when it is absent."""
        if isinstance(body, dict) and isinstance(body.get("count"), int):
            return body["count"]
        return None

    def next_cursor(self, body: Any) -> str | None:
        """The search pages by number, so there is no cursor."""
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope minus the results and its total: the facets,
        the page size, the current page, and the total page count."""
        if not isinstance(body, dict):
            return {}
        return {
            key: value for key, value in body.items() if key not in _EXCLUDED_FROM_META
        }


__all__ = ["PubtatorUnwrapper"]
