"""bibliofabric ``ResponseUnwrapper`` for the DBLP search API.

A DBLP search envelope nests the hits under ``result.hits.hit``. Every
``hit`` object carries ``info`` (the record fields), ``@score`` and ``@id``.
Attribute-style keys are read from the raw JSON where they live; only the
``info`` objects reach the record models. When a query matches nothing, the
``hits`` object carries no ``hit`` key at all.
"""

from typing import Any


def _result(body: Any) -> dict[str, Any]:
    if not isinstance(body, dict):
        return {}
    result = body.get("result")
    return result if isinstance(result, dict) else {}


def _hits(body: Any) -> dict[str, Any]:
    hits = _result(body).get("hits")
    return hits if isinstance(hits, dict) else {}


def _raw_hits(body: Any) -> list[Any]:
    raw = _hits(body).get("hit")
    if isinstance(raw, list):
        return raw
    if isinstance(raw, dict):
        return [raw]
    return []


class DblpUnwrapper:
    """Extracts hits, totals, and metadata from DBLP search JSON."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the ``info`` object of every hit, in hit order."""
        return [
            hit["info"]
            for hit in _raw_hits(body)
            if isinstance(hit, dict) and isinstance(hit.get("info"), dict)
        ]

    def item(self, body: Any) -> dict[str, Any]:
        """Return the first hit's ``info``, or an empty dict."""
        results = self.results(body)
        return results[0] if results else {}

    def total(self, body: Any) -> int | None:
        """Return ``result.hits.@total`` as an int, or ``None`` when absent."""
        total = _hits(body).get("@total")
        if isinstance(total, str) and total.isdigit():
            return int(total)
        if isinstance(total, int) and not isinstance(total, bool):
            return total
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; DBLP pages by the ``f`` offset only."""
        del body
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope minus the hits.

        Carries ``query``, ``status``, ``time``, ``completions``, and the
        ``hits`` counters (``@total``, ``@computed``, ``@sent``, ``@first``).
        """
        result = _result(body)
        meta: dict[str, Any] = {}
        for key, value in result.items():
            if key == "hits" and isinstance(value, dict):
                meta["hits"] = {k: v for k, v in value.items() if k != "hit"}
            else:
                meta[key] = value
        return meta


__all__ = ["DblpUnwrapper"]
