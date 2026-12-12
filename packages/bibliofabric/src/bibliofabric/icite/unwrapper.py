"""iCite implementation of bibliofabric's ``ResponseUnwrapper`` protocol.

Every iCite JSON answer is ``{"data": [record, ...]}``. The single-record
route answers ``{"data": []}`` for a PubMed id that iCite does not know,
with status 200, so a reader of one record raises :class:`NotFoundError`
on the empty list instead of reporting a wrong empty model.
"""

from typing import Any

from bibliofabric.exceptions import APIError, NotFoundError


class ICiteUnwrapper:
    """Extracts records, totals, and metadata from iCite JSON."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the ``data`` list of an answer.

        Raises:
            APIError: The body has no ``data`` list.
        """
        data = self._object(body).get("data")
        if not isinstance(data, list):
            raise APIError("iCite answer has no data list", body=body)
        return data

    def item(self, body: Any) -> dict[str, Any]:
        """Return the first record of an answer.

        Raises:
            NotFoundError: The ``data`` list is empty (the PubMed id is
                not in iCite).
            APIError: The body has no ``data`` list.
        """
        data = self.results(body)
        if not data:
            raise NotFoundError("iCite has no record for that PubMed id")
        return data[0]

    def total(self, body: Any) -> int | None:
        """Return ``None``; iCite answers no totals."""
        del body
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; iCite has no paging."""
        del body
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return an empty mapping; iCite answers no metadata."""
        del body
        return {}

    @staticmethod
    def _object(body: Any) -> dict[str, Any]:
        """Return ``body`` as a JSON object.

        Raises:
            APIError: The body is not a JSON object.
        """
        if not isinstance(body, dict):
            raise APIError(
                f"iCite answer is not a JSON object but {type(body).__name__}",
                body=body,
            )
        return body


__all__ = ["ICiteUnwrapper"]
