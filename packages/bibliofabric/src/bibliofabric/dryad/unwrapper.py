"""Dryad implementation of bibliofabric's ``ResponseUnwrapper`` protocol.

Dryad answers HAL+JSON. List envelopes carry the records under
``_embedded`` (the embedded key is ``stash:datasets``, ``stash:versions``,
or ``stash:files`` depending on the route), the grand total in ``total``,
the page size in ``count``, and the paging links in ``_links``. A page's
``_links.next`` href just bumps ``page``, so the framework walks the routes
by page number and ``next_cursor`` is always ``None``. Single-record routes
answer the record itself, with no envelope.
"""

from typing import Any

from bibliofabric.exceptions import APIError


class DryadUnwrapper:
    """Extracts results, totals, and metadata from Dryad HAL envelopes."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the records embedded under the single ``stash:*`` key."""
        embedded = body.get("_embedded") if isinstance(body, dict) else None
        if not isinstance(embedded, dict):
            return []
        for value in embedded.values():
            if isinstance(value, list):
                return [record for record in value if isinstance(record, dict)]
        return []

    def item(self, body: Any) -> dict[str, Any]:
        """Return the record itself; Dryad single routes are unwrapped.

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
        """Return ``total``, or ``None`` when absent."""
        total = body.get("total") if isinstance(body, dict) else None
        if isinstance(total, int) and not isinstance(total, bool):
            return total
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; Dryad pages by page number only."""
        del body
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope minus the records (``_links``, ``count``, ``total``)."""
        if not isinstance(body, dict):
            return {}
        return {key: value for key, value in body.items() if key != "_embedded"}


__all__ = ["DryadUnwrapper"]
