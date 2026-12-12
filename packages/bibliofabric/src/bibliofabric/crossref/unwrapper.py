"""Crossref-specific response unwrapper.

Teaches bibliofabric how to navigate the Crossref JSON envelope::

    {
        "status": "ok",
        "message-type": "work-list",
        "message-version": "1.0.0",
        "message": {
            "total-results": 186261242,
            "items-per-page": 20,
            "next-cursor": "MTAyNzU1NjE0MzAwMCwxMC4xMDY3...",
            "items": [{...}, {...}],
        },
    }

Single-item routes (``/works/{doi}``, ``/journals/{issn}``, ...) put the
entity itself in ``message``; the remaining envelope metadata (facets,
totals, cursors) surfaces through :meth:`CrossrefUnwrapper.meta`.
"""

from typing import Any

from bibliofabric.exceptions import APIError
from bibliofabric.unwrap import ResponseUnwrapper, require_list


def _envelope_int(
    message: dict[str, Any], key: str, *, source: str = "/beta/datacitations"
) -> int | None:
    """Read an integer field of ``message`` strictly.

    The beta route has sent booleans and non-numeric strings in its envelope;
    anything that is not an ``int`` or a digit string raises
    :class:`bibliofabric.APIError` with the envelope attached instead of
    coercing the value. ``source`` names the route in the error message. The
    core's unwrap context attaches the request and response of the call that
    produced the payload.
    """
    value = message.get(key)
    if value is None:
        return None
    is_int = isinstance(value, int) and not isinstance(value, bool)
    is_digit_str = isinstance(value, str) and value.isdecimal()
    if not (is_int or is_digit_str):
        raise APIError(
            f"Crossref {source} sent a non-integer {key!r}: {value!r}.",
            body=message,
        )
    return int(value)


class CrossrefUnwrapper(ResponseUnwrapper):
    """Crossref implementation of the ResponseUnwrapper protocol."""

    @staticmethod
    def _message(body: dict[str, Any]) -> dict[str, Any]:
        """Return the ``message`` body, tolerating list-valued error bodies."""
        message = body.get("message")
        return message if isinstance(message, dict) else {}

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Extract the list of results from ``message.items``.

        A Crossref work-list answer always carries ``message.items``, even
        when it is empty; a body without the key is a malformed answer and
        raises :class:`APIError` instead of reading as an empty page.
        """
        message = self._message(body) if isinstance(body, dict) else {}
        return require_list(message, "Crossref", "items")

    def item(self, body: Any) -> dict[str, Any]:
        """Extract a single item; Crossref GET ``/{route}/{id}`` returns it in ``message``."""
        return self._message(body)

    def total(self, body: Any) -> int | None:
        """Extract the total count from ``message.total-results``.

        Strict like the beta envelope reader: a boolean or a non-numeric
        string raises :class:`bibliofabric.APIError` instead of coercing, so
        a malformed total cannot silently miscount pages.
        """
        return _envelope_int(self._message(body), "total-results", source="REST API")

    def next_cursor(self, body: Any) -> str | None:
        """Extract the next cursor from ``message.next-cursor``."""
        cursor = self._message(body).get("next-cursor")
        return str(cursor) if cursor is not None else None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the ``message`` body minus the results (facets, totals)."""
        meta = dict(self._message(body))
        meta.pop("items", None)
        return meta


class DataCitationsUnwrapper(CrossrefUnwrapper):
    """Unwrapper for the beta ``/beta/datacitations`` route.

    Same ``message`` envelope as the REST API, but the resume state is the
    0-based ``next-page`` page number (surfaced as ``page.next_cursor``),
    and the envelope integers are validated strictly: the route has sent
    booleans and non-numeric strings, and coercing them would silently
    miscount. A malformed integer raises :class:`bibliofabric.APIError`
    with the envelope attached; the core's unwrap context adds the request
    and response of the call that produced it.
    """

    @staticmethod
    def _message(body: Any) -> dict[str, Any]:
        """Require the ``message`` object; the route never answers without one."""
        message = body.get("message") if isinstance(body, dict) else None
        if not isinstance(message, dict):
            raise APIError(
                "Crossref /beta/datacitations answered without a message object.",
                body=body,
            )
        return message

    def total(self, body: Any) -> int | None:
        """Extract ``message.total-results`` strictly."""
        return _envelope_int(self._message(body), "total-results")

    def next_cursor(self, body: Any) -> str | None:
        """Extract the next 0-based page number from ``message.next-page``."""
        page = _envelope_int(self._message(body), "next-page")
        return str(page) if page is not None else None
