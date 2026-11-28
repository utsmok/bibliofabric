"""Minimal response unwrapper for the ISSN Portal.

The JSON-LD record routes answer a single node with no envelope, and the
HTML routes are read outside the unwrapper. The bibliofabric resource
plumbing still requires an unwrapper; the methods below treat the whole
body as the item and report no totals or metadata.
"""

from typing import Any

from bibliofabric.exceptions import ValidationError


class SeriatimUnwrapper:
    """Treats the JSON body as the item; there is no envelope to unwrap."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return ``[]``; the Portal has no list envelope."""
        return []

    def item(self, body: Any) -> dict[str, Any]:
        """Return the body itself when it is a JSON object.

        Anything else is a wrong-shaped payload and raises
        :class:`~bibliofabric.exceptions.ValidationError` (the protocol
        passes the body only, so the HTTP context is attached by the caller
        that holds the response).
        """
        if not isinstance(body, dict):
            raise ValidationError(
                f"Expected one JSON-LD object, got {type(body).__name__}.",
                raw=body,
                error=ValueError("not a JSON object"),
            )
        return body

    def total(self, body: Any) -> int | None:
        """Return ``None``; record routes carry no total."""
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; there is no cursor paging."""
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return an empty metadata mapping."""
        return {}


__all__ = ["SeriatimUnwrapper"]
