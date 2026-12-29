"""Internet Archive Scholar implementation of the ``ResponseUnwrapper`` protocol.

An entity route answers the bare JSON object. A list route answers
``{"items": [...], "count": <total>}``; ``count`` is the total across every
page, not the length of ``items``.
"""

from typing import Any

from bibliofabric.exceptions import APIError
from bibliofabric.unwrap import require_list


class InternetArchiveScholarUnwrapper:
    """Reads the bare entity object and the ``items``/``count`` list envelope."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return ``items``; an answer without an ``items`` list raises :class:`APIError`."""
        return require_list(body, "Internet Archive Scholar", "items")

    def item(self, body: Any) -> dict[str, Any]:
        """Return the entity object.

        Raises:
            APIError: The body is not a JSON object.
        """
        if not isinstance(body, dict):
            raise APIError(
                "Internet Archive Scholar answer is not a JSON object but "
                f"{type(body).__name__}",
                body=body,
            )
        return body

    def total(self, body: Any) -> int | None:
        """Return ``count``, the total across every page."""
        total = body.get("count") if isinstance(body, dict) else None
        if isinstance(total, int) and not isinstance(total, bool):
            return total
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; the lists page by offset only."""
        del body
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope minus ``items``."""
        if not isinstance(body, dict):
            return {}
        return {key: value for key, value in body.items() if key != "items"}


__all__ = ["InternetArchiveScholarUnwrapper"]
