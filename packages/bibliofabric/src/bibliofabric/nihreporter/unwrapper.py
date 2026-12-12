"""Unwrapper for the NIH RePORTER search responses.

Every search answer is one JSON object with ``results`` (the page of
records) and ``meta`` (``total``, ``offset``, ``limit``, ``sort_field``,
``sort_order``, ``sorted_by_relevance``, ``search_id``, and ``properties``,
which carries the RePORTER web URL of the search). There are no cursors;
paging runs through ``offset`` and ``limit`` only.
"""

from typing import Any

from bibliofabric.unwrap import require_list


class NihReporterUnwrapper:
    """Read records, totals, and metadata out of a RePORTER search body."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the records of the ``results`` array, in order.

        A RePORTER search answer always carries ``results``, even when it
        is empty; a body without the key is a malformed answer and raises
        :class:`APIError` instead of reading as an empty page.
        """
        return require_list(body, "NIH RePORTER", "results")

    def item(self, body: Any) -> dict[str, Any]:
        """Return the first record of the ``results`` array, or ``{}``.

        The API has no single-record route, so this only fires for callers
        that hand a search body to a model directly.
        """
        if isinstance(body, dict) and isinstance(body.get("results"), list):
            for item in body["results"]:
                if isinstance(item, dict):
                    return item
        return {}

    def total(self, body: Any) -> int | None:
        """Return ``meta.total`` when it is an integer."""
        meta = body.get("meta") if isinstance(body, dict) else None
        total = meta.get("total") if isinstance(meta, dict) else None
        if isinstance(total, int) and not isinstance(total, bool):
            return total
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; RePORTER pages by offset and has no cursors."""
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope minus ``results``."""
        if not isinstance(body, dict):
            return {}
        return {key: value for key, value in body.items() if key != "results"}


__all__ = ["NihReporterUnwrapper"]
