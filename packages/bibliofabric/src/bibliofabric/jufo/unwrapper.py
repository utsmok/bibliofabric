"""JUFO implementation of bibliofabric's ``ResponseUnwrapper`` protocol.

Both routes answer a bare JSON array: the search route carries zero or more
hit stubs, the single-channel route zero or one record. A body of another
shape raises ``APIError``; the empty array of a missing channel raises
``NotFoundError``.
"""

from typing import Any

from bibliofabric.exceptions import APIError, NotFoundError


class JufoUnwrapper:
    """Extracts hits and records from JUFO JSON arrays."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the array of a search answer.

        Raises:
            APIError: The body is not a JSON array.
        """
        if not isinstance(body, list):
            raise APIError(
                f"JUFO answer is not a JSON array but {type(body).__name__}",
                body=body,
            )
        return body

    def item(self, body: Any) -> dict[str, Any]:
        """Return the one record of a single-channel answer.

        Raises:
            NotFoundError: The array is empty, so the channel does not exist.
            APIError: The body is not an array or carries more than one record.
        """
        if isinstance(body, list):
            if not body:
                raise NotFoundError(
                    "The JUFO API returned no channel for this id (empty answer)."
                )
            if len(body) == 1:
                record = body[0]
                if isinstance(record, dict):
                    return record
            raise APIError(
                f"JUFO single-channel answer carries {len(body)} records; "
                "expected exactly one",
                body=body,
            )
        raise APIError(
            f"JUFO answer is not a JSON array but {type(body).__name__}",
            body=body,
        )

    def total(self, body: Any) -> int | None:
        """Return ``None``; the API reports no totals."""
        del body
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; the API does not page."""
        del body
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return an empty mapping; the answer carries no metadata."""
        del body
        return {}


__all__ = ["JufoUnwrapper"]
