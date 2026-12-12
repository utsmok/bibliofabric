"""bibliofabric ``ResponseUnwrapper`` for the parsed BASE search response.

The client parses each XML answer with :func:`bibliofabric.base.solr.parse_search_response`
first; this unwrapper then reads that dict, so the framework helpers see the
same shape as for a JSON API. The interface pages by ``offset`` and has no
cursor, so ``next_cursor`` is always ``None``.
"""

from typing import Any

from bibliofabric.unwrap import require_list

_META_RESPONSE_KEYS = ("start", "maxScore")


class BaseUnwrapper:
    """Extracts records, totals, and metadata from a parsed search response."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the ``<doc>`` records of the ``result`` element, in order.

        A parsed BASE answer always carries ``response.docs``, even when it
        is empty; a body without the key is a malformed parse and raises
        :class:`APIError` instead of reading as an empty page.
        """
        return require_list(body, "BASE", "response", "docs")

    def item(self, body: Any) -> dict[str, Any]:
        """Return the first record, or an empty dict for an empty result."""
        results = self.results(body)
        return results[0] if results else {}

    def total(self, body: Any) -> int | None:
        """Return ``numFound`` of the ``result`` element."""
        response = body.get("response") if isinstance(body, dict) else None
        total = response.get("numFound") if isinstance(response, dict) else None
        if isinstance(total, int) and not isinstance(total, bool):
            return total
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; the API pages by ``offset`` and has no cursor."""
        del body
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope minus the records.

        The result carries ``facet_counts``, the ``responseHeader`` request
        echo, and, from the ``result`` element, ``start`` and ``maxScore``.
        """
        if not isinstance(body, dict):
            return {}
        meta = {key: value for key, value in body.items() if key != "response"}
        response = body.get("response")
        if isinstance(response, dict):
            for key in _META_RESPONSE_KEYS:
                if key in response:
                    meta[key] = response[key]
        return meta


__all__ = ["BaseUnwrapper"]
