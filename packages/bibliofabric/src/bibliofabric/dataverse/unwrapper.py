"""Dataverse implementation of bibliofabric's ``ResponseUnwrapper`` protocol.

Every Dataverse answer is the envelope ``{"status": "OK", "data": ...}``.
The search route answers ``data`` as an object whose records live in
``data.items``; most list routes (the versions of a dataset, the contents
of a collection) answer ``data`` as a bare list. Single-record routes
answer ``data`` as one object. There are no cursors: paging restarts at a
new ``start`` offset, so ``next_cursor`` is always ``None``.
"""

from typing import Any

from bibliofabric.exceptions import APIError


class DataverseUnwrapper:
    """Extracts results, totals, and metadata from Dataverse JSON."""

    @staticmethod
    def _data(body: Any) -> Any:
        """Return the ``data`` member of the envelope, or ``None``."""
        return body.get("data") if isinstance(body, dict) else None

    def results(self, body: Any) -> list[Any]:
        """Return the records of a list answer, in order.

        The search route keeps its records in ``data.items``; the list
        routes answer ``data`` as a bare JSON array, which on some routes
        (collection facets, for example) carries plain strings. A body
        whose ``data`` is neither the object with ``items`` nor the bare
        array is a malformed answer and raises :class:`APIError` instead
        of reading as an empty page.
        """
        data = self._data(body)
        records = data.get("items") if isinstance(data, dict) else data
        if not isinstance(records, list):
            raise APIError(
                "Expected a Dataverse search envelope with a data list or "
                f"a data.items list, got {type(data).__name__} in data."
            )
        return records

    def item(self, body: Any) -> dict[str, Any]:
        """Return the single record of a single-record route.

        A body whose ``data`` is missing or is not a JSON object is an
        upstream error, so this raises :class:`APIError` instead of
        returning an empty record that would validate into an
        all-``None`` model. Resource clients check the body themselves
        first, so their errors carry the response.
        """
        data = self._data(body)
        if not isinstance(data, dict):
            raise APIError(
                f"The route answered {type(data).__name__} instead of a "
                "JSON object in its data member."
            )
        return data

    def total(self, body: Any) -> int | None:
        """Return ``data.total_count`` of a search answer, or ``None``."""
        data = self._data(body)
        total = data.get("total_count") if isinstance(data, dict) else None
        if isinstance(total, int) and not isinstance(total, bool):
            return total
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; Dataverse pages by ``start`` offset only."""
        del body
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope and ``data`` extras around the results.

        For a search answer this keeps ``q``, ``start``,
        ``count_in_response``, ``spelling_alternatives``, and ``facets``.
        For a bare-list answer it keeps the envelope extras, which on
        Dataverse are none.
        """
        if not isinstance(body, dict):
            return {}
        data = body.get("data")
        if not isinstance(data, dict):
            return {key: value for key, value in body.items() if key != "data"}
        return {
            key: value
            for key, value in {**body, **data}.items()
            if key not in ("data", "items")
        }


__all__ = ["DataverseUnwrapper"]
