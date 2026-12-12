"""bibliofabric ``ResponseUnwrapper`` for the bioRxiv API envelopes.

Every answer carries ``messages`` (a list with one object, or one object on
the statistics routes) and the records under ``collection``, or under
``"bioRxiv content statistics"`` / ``"medRxiv content statistics"`` on the
statistics routes. ``messages[0].status`` is ``ok``, a ``no ... found``
text for an empty answer, or an error text such as ``Both dates must be in
yyyy-mm-dd format`` (the API still answers HTTP 200).
"""

from typing import Any

import httpx

from bibliofabric import APIError, attached_request

_STATISTICS_SUFFIX = "content statistics"


def _message(body: Any) -> dict[str, Any]:
    """Return the first ``messages`` object, or an empty dict."""
    messages = body.get("messages") if isinstance(body, dict) else None
    if isinstance(messages, list) and messages and isinstance(messages[0], dict):
        return messages[0]
    return messages if isinstance(messages, dict) else {}


def check_status(body: Any, *, response: httpx.Response | None = None) -> None:
    """Raise :class:`APIError` for an error status in ``messages``.

    ``ok`` in any capitalization passes, and so does the ``no ... found``
    family the API sends for empty answers. A status containing ``not
    recognizable`` also passes: the API sends ``DOI <doi> not recognizable``
    with no records when a DOI has none. Every other status names a
    request the API rejected; the raised error carries ``request`` and
    ``response`` when they are known.
    """
    status = str(_message(body).get("status") or "").strip()
    lowered = status.lower()
    if (
        lowered == "ok"
        or (lowered.startswith("no ") and "found" in lowered)
        or "not recognizable" in lowered
    ):
        return
    raise APIError(
        f"The bioRxiv API rejected the request: {status!r}.",
        body=_message(body),
        request=attached_request(response),
        response=response,
    )


class RxivUnwrapper:
    """Extracts records, totals, and metadata from bioRxiv envelopes."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the records of ``collection`` or of the statistics key.

        An ``rxiv`` list answer always carries ``collection`` or a
        ``*_statistics`` list, even when it is empty; a body with neither
        is a malformed answer and raises :class:`APIError` instead of
        reading as an empty page.
        """
        records = body.get("collection") if isinstance(body, dict) else None
        if records is None:
            records = next(
                (
                    value
                    for key, value in (body.items() if isinstance(body, dict) else ())
                    if key.endswith(_STATISTICS_SUFFIX)
                ),
                None,
            )
        if not isinstance(records, list):
            raise APIError(
                "Expected an rxiv answer with a collection or statistics "
                f"list, got {type(body).__name__}."
            )
        return records

    def item(self, body: Any) -> dict[str, Any]:
        """Return the first record, or an empty dict."""
        records = self.results(body)
        return records[0] if records else {}

    def total(self, body: Any) -> int | None:
        """Return ``messages[0].total`` (sent as a string or a number)."""
        return _as_int(_message(body).get("total"))

    def next_cursor(self, body: Any) -> str | None:
        """Return ``cursor + count`` while records remain, else ``None``.

        The API sends ``cursor`` as a number on the first page and as a
        string on later pages, so both forms count. Without a usable
        ``cursor`` or ``count``, or when the page does not advance, there
        is no next page. Without a ``total``, iteration continues; the
        routes stop on the first empty page.
        """
        info = _message(body)
        total = self.total(body)
        cursor, count = _as_int(info.get("cursor")), _as_int(info.get("count"))
        if cursor is None or cursor < 0 or not count or count <= 0:
            return None
        following = cursor + count
        if total is not None and following >= total:
            return None
        return str(following)

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the ``messages`` object."""
        return dict(_message(body))


def _as_int(value: Any) -> int | None:
    """Return ``value`` as an int when it is one or a string of digits."""
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return int(value) if isinstance(value, str) and value.isdigit() else None


__all__ = ["RxivUnwrapper", "check_status"]
