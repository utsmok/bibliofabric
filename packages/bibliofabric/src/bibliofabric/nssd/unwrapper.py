"""iCite-style unwrapper for the NSSD search envelope.

Every NSSD answer is ``{"result": true, "code": 200, "data": {"total": N,
"rows": [...], "pages": P}}``. The route answers a zero-total envelope for
an empty result, so an empty ``rows`` list is a real empty result, not a
missing record; NSSD has no single-record route at all.
"""

from typing import Any

from bibliofabric.exceptions import APIError


class NssdUnwrapper:
    """Extracts records, totals, and metadata from NSSD JSON."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the ``data.rows`` list of an answer.

        Raises:
            APIError: The body has no ``data`` object or no ``rows`` list.
        """
        return self._rows(self._data(body))

    def item(self, body: Any) -> dict[str, Any]:
        """Return the first row.

        NSSD has no single-record route, so nothing in the client calls
        this; it stays faithful to the envelope should a caller use it.

        Raises:
            APIError: The body has no ``data`` object or no ``rows`` list.
        """
        rows = self.results(body)
        return rows[0] if rows else {}

    def total(self, body: Any) -> int | None:
        """Return ``data.total``."""
        total = self._data(body).get("total")
        if isinstance(total, int):
            return total
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; NSSD pages by page number, not by cursor."""
        del body
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope without the rows: total, pages, and flags."""
        data = self._data(body)
        return {key: value for key, value in data.items() if key != "rows"}

    def _data(self, body: Any) -> dict[str, Any]:
        """Return the ``data`` object of an answer.

        Raises:
            APIError: The body is not a JSON object with a ``data`` object.
        """
        if not isinstance(body, dict):
            raise APIError(
                f"NSSD answer is not a JSON object but {type(body).__name__}",
                body=body,
            )
        data = body.get("data")
        if not isinstance(data, dict):
            raise APIError("NSSD answer has no data object", body=body)
        return data

    def _rows(self, data: dict[str, Any]) -> list[dict[str, Any]]:
        """Return the ``rows`` list of a data object.

        Raises:
            APIError: ``rows`` is missing or not a list.
        """
        rows = data.get("rows")
        if not isinstance(rows, list):
            raise APIError("NSSD answer has no rows list", body=data)
        return rows


__all__ = ["NssdUnwrapper"]
