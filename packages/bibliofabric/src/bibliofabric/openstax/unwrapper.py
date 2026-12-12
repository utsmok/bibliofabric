"""Reader for the OpenStax CMS API envelopes.

Two shapes come back:

- List routes (``/pages/``) wrap records in ``items`` and report the
  total as ``meta.total_count``.
- Single-record routes (``/pages/{id}/``) return the page itself, no
  envelope.

Validation problems (an unknown ``type``, a non-integer ``limit``) come
back as HTTP 200 with a ``message`` body and no ``items`` key, which
:meth:`OpenStaxUnwrapper.results` reports as :class:`APIError`.
"""

from typing import Any

from bibliofabric.exceptions import APIError


class OpenStaxUnwrapper:
    """Extracts records, totals, and metadata from OpenStax CMS JSON."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the ``items`` records of a list body.

        Raises:
            APIError: The body is not a JSON object, carries no ``items``
                list (the shape of an upstream validation error), or is a
                JSON string (unknown-host fallbacks answer HTML, which the
                client rejects before this point).
        """
        envelope = self._object(body)
        items = envelope.get("items")
        if isinstance(items, list):
            return items
        message = envelope.get("message")
        raise APIError(
            f"OpenStax answer carries no items list: {message!r}"
            if message
            else "OpenStax answer has no items list",
            body=body,
        )

    def item(self, body: Any) -> dict[str, Any]:
        """Return the page itself; OpenStax single routes are unwrapped.

        Raises:
            APIError: The body is not a JSON object.
        """
        return self._object(body)

    def total(self, body: Any) -> int | None:
        """Return ``meta.total_count``, or ``None`` when it is absent."""
        envelope = self._object(body)
        meta = envelope.get("meta")
        if isinstance(meta, dict):
            total = meta.get("total_count")
            if isinstance(total, int) and not isinstance(total, bool):
                return total
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; OpenStax pages by limit and offset only."""
        del body
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the ``meta`` object of a list body."""
        envelope = self._object(body)
        meta = envelope.get("meta")
        return meta if isinstance(meta, dict) else {}

    @staticmethod
    def _object(body: Any) -> dict[str, Any]:
        """Return ``body`` as the JSON object of an OpenStax answer.

        Raises:
            APIError: The body is not a JSON object.
        """
        if not isinstance(body, dict):
            raise APIError(
                f"OpenStax answer is not a JSON object but {type(body).__name__}",
                body=body,
            )
        return body


__all__ = ["OpenStaxUnwrapper"]
