"""Open Textbook Library implementation of bibliofabric's
``ResponseUnwrapper`` protocol.

The API wraps every JSON answer in ``{"data": ...}``. List routes add a
``links`` object with ``self``, ``total_pages``, ``total_count``, and the
``next`` and ``prev`` page URLs; the subject list route has no ``links``.
A missing textbook answers HTTP 404 with ``{"error": "Not Found"}``, which
the core maps to :class:`~bibliofabric.exceptions.NotFoundError` before the
unwrapper runs.
"""

from typing import Any

from bibliofabric.exceptions import APIError

_LINK_META_KEYS = ("total_pages", "total_count")


class OtlUnwrapper:
    """Extracts results, totals, and page metadata from Open Textbook Library JSON."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the ``data`` list of a search or subject answer.

        Raises:
            APIError: The body has no ``data`` list.
        """
        items = self._object(body).get("data")
        if not isinstance(items, list):
            raise APIError("Open Textbook Library answer has no data list", body=body)
        return items

    def item(self, body: Any) -> dict[str, Any]:
        """Return the ``data`` object of a textbook answer.

        Raises:
            APIError: The body has no ``data`` object.
        """
        item = self._object(body).get("data")
        if not isinstance(item, dict):
            raise APIError("Open Textbook Library answer has no data object", body=body)
        return item

    def total(self, body: Any) -> int | None:
        """Return ``links.total_count``, or ``None`` when the answer has no links."""
        links = self._object(body).get("links")
        if not isinstance(links, dict):
            return None
        total = links.get("total_count")
        if isinstance(total, int) and not isinstance(total, bool):
            return total
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; the API pages by page number only."""
        del body
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return ``links.total_pages`` (and ``total_count``) when present."""
        links = self._object(body).get("links")
        if not isinstance(links, dict):
            return {}
        return {key: links[key] for key in _LINK_META_KEYS if key in links}

    @staticmethod
    def _object(body: Any) -> dict[str, Any]:
        """Return ``body`` as the JSON object of an answer.

        Raises:
            APIError: The body is not a JSON object.
        """
        if not isinstance(body, dict):
            raise APIError(
                "Open Textbook Library answer is not a JSON object but "
                f"{type(body).__name__}",
                body=body,
            )
        return body


__all__ = ["OtlUnwrapper"]
