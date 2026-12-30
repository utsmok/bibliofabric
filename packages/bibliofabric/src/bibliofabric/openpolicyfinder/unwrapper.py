"""Unwrapper for the JSON envelope of the Open Policy Finder list routes.

``/retrieve`` answers ``{"items": [...], "next_search_after": "[]",
"totalHits": N}``; ``/retrieve_by_id`` answers ``{"items": [...]}``. The
``next_search_after`` value is the literal string to pass back as the
``search_after`` query parameter, and it is ``"[]"`` (or absent) once the
result set is exhausted.
"""

import json
from typing import Any

from bibliofabric.exceptions import APIError, NotFoundError


class OpenPolicyFinderUnwrapper:
    """Read results, totals, cursors, and metadata from the API envelope."""

    @staticmethod
    def _items(body: Any) -> list[Any]:
        if not isinstance(body, dict) or not isinstance(body.get("items"), list):
            raise APIError(
                "Expected a JSON object with an items list from Open Policy "
                f"Finder, got {type(body).__name__}."
            )
        return body["items"]

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the record objects of ``items``, in order."""
        return [item for item in self._items(body) if isinstance(item, dict)]

    def item(self, body: Any) -> dict[str, Any]:
        """Return the first record of ``items``.

        Raises:
            APIError: The body is not a JSON object with an ``items`` list,
                or its first entry is not a JSON object.
            NotFoundError: ``items`` is empty.
        """
        items = self._items(body)
        if not items:
            raise NotFoundError(
                "Open Policy Finder returned no record for the requested identifier.",
                body=body,
            )
        if not isinstance(items[0], dict):
            raise APIError(
                "Expected a JSON object in Open Policy Finder items list, "
                f"got {type(items[0]).__name__}.",
                body=body,
            )
        return items[0]

    def total(self, body: Any) -> int | None:
        """Return ``totalHits`` when it is an integer."""
        if isinstance(body, dict):
            total = body.get("totalHits")
            if isinstance(total, int) and not isinstance(total, bool):
                return total
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return the ``search_after`` token for the next page.

        A ``None`` result means exhausted. An empty or ``[]`` token, or a
        ``null`` value, all mean exhausted; a list serializes back to the
        JSON string the query parameter carries.
        """
        if not isinstance(body, dict):
            return None
        token = body.get("next_search_after")
        if isinstance(token, list):
            token = json.dumps(token)
        if not isinstance(token, str):
            return None
        stripped = token.strip()
        if stripped in ("", "[]"):
            return None
        return token

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope minus ``items``."""
        if not isinstance(body, dict):
            return {}
        return {key: value for key, value in body.items() if key != "items"}


__all__ = ["OpenPolicyFinderUnwrapper"]
