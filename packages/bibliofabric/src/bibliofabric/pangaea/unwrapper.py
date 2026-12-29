"""The unwrapper of the PANGAEA search index.

A search answer is an Elasticsearch envelope: ``{"took", "timed_out",
"_shards", "hits": {"total": 15858, "max_score", "hits": [...]}}``; on
2026-12-29 ``total`` was a plain number. Each hit becomes one record through
:func:`bibliofabric.pangaea.thumb.flatten_hit`. A rejected query (Lucene
syntax it cannot parse, a field it does not index) answers HTTP 400 and a
window above 10,000 answers HTTP 500; both raise before an unwrapper runs.

The DOI landing answers one JSON-LD document per request and reads its body
through the core ``NullUnwrapper``.
"""

from typing import Any

from bibliofabric.exceptions import APIError, NotFoundError

from .thumb import flatten_hit


class PangaeaSearchUnwrapper:
    """Reads the Elasticsearch envelope of the search index."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the flattened records of ``hits.hits``.

        Raises:
            APIError: The body has no ``hits.hits`` list.
        """
        return [flatten_hit(hit) for hit in self._hits(body)]

    def item(self, body: Any) -> dict[str, Any]:
        """Return the first record of ``hits.hits``.

        Raises:
            APIError: The body has no ``hits.hits`` list.
            NotFoundError: The answer holds no hit.
        """
        hits = self._hits(body)
        if not hits:
            raise NotFoundError("PANGAEA search returned no hit.", body=body)
        return flatten_hit(hits[0])

    def total(self, body: Any) -> int | None:
        """Return ``hits.total``, a plain number on this index (measured
        2026-12-29) or an object with ``value`` on newer Elasticsearch
        releases; ``None`` when absent."""
        return _count(self._object(body).get("hits", {}).get("total"))

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; the index pages by ``from`` and ``size``."""
        del body
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return ``took``, ``timed_out``, ``max_score``, and the relation of the total."""
        envelope = self._object(body)
        hits = envelope.get("hits")
        hits = hits if isinstance(hits, dict) else {}
        meta: dict[str, Any] = {
            key: envelope[key] for key in ("took", "timed_out") if key in envelope
        }
        meta["max_score"] = hits.get("max_score")
        total = hits.get("total")
        if isinstance(total, dict) and total.get("relation") is not None:
            meta["total_relation"] = total["relation"]
        return meta

    def _hits(self, body: Any) -> list[dict[str, Any]]:
        """Return the ``hits`` list of the envelope, each member an object.

        Raises:
            APIError: The body has no ``hits.hits`` list of objects.
        """
        hits = self._object(body).get("hits", {}).get("hits")
        if not isinstance(hits, list) or not all(isinstance(h, dict) for h in hits):
            raise APIError("PANGAEA search answer has no hits list", body=body)
        return hits

    @staticmethod
    def _object(body: Any) -> dict[str, Any]:
        """Return ``body`` as a JSON object.

        Raises:
            APIError: The body is not a JSON object.
        """
        if not isinstance(body, dict):
            raise APIError(
                f"PANGAEA search answer is not a JSON object but {type(body).__name__}",
                body=body,
            )
        return body


def _count(value: Any) -> int | None:
    """Return an integer count from a number or an Elasticsearch total object."""
    if isinstance(value, dict):
        value = value.get("value")
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return None


__all__ = ["PangaeaSearchUnwrapper"]
