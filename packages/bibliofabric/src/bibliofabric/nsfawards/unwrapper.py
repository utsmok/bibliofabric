"""Unwrapper for the NSF Award Search responses.

Every v1 body nests under ``response``: records in ``award`` (a list, or a
single object for the by-id route), paging state in ``metadata``, and
failure reports in ``serviceNotification``. NSF sends error bodies with
HTTP 200, so the notification check must run on every read; an error body
left unchecked would look like an empty result.
"""

from typing import Any

from bibliofabric import APIError, NotFoundError

_ERROR_CODES = {
    "AwardAPI-001": "no search parameter was sent",
    "AwardAPI-002": "invalid parameters",
    "AwardAPI-003": "no award found",
    "AwardAPI-004": "the request failed upstream",
}


def _notifications(body: Any) -> list[dict[str, Any]]:
    """Return the ``serviceNotification`` entries of an error body."""
    if not isinstance(body, dict):
        return []
    response = body.get("response")
    if not isinstance(response, dict):
        return []
    entries = response.get("serviceNotification")
    if not isinstance(entries, list):
        return []
    return [entry for entry in entries if isinstance(entry, dict)]


def _raise_notifications(body: Any) -> None:
    """Raise :class:`APIError` when the body carries service notifications."""
    entries = _notifications(body)
    if not entries:
        return
    parts = []
    for entry in entries:
        code = str(entry.get("notificationCode", "unknown"))
        text = str(entry.get("notificationMessage", "")).strip()
        meaning = _ERROR_CODES.get(code, "service notification")
        parts.append(f"{code} ({meaning}): {text}" if text else f"{code}: {meaning}")
    raise APIError("; ".join(parts), body=body)


def _award_records(body: Any) -> list[dict[str, Any]]:
    """Return the award records of the body, in order.

    An NSF search answer always carries ``response.award``, even when it
    is empty; a ``response`` object without the key is a malformed answer
    and raises :class:`APIError` instead of reading as an empty page.
    """
    _raise_notifications(body)
    if not isinstance(body, dict):
        raise APIError(f"Expected an NSF object body, got {type(body).__name__}.")
    response = body.get("response")
    if not isinstance(response, dict):
        raise APIError(
            "Expected an NSF envelope with a response object, got "
            f"{type(response).__name__} in response."
        )
    records = response.get("award")
    if isinstance(records, dict):
        return [records]
    if not isinstance(records, list):
        raise APIError(
            "Expected an NSF envelope with a response.award list, got "
            f"{type(records).__name__} in response.award."
        )
    return records


class NsfAwardsUnwrapper:
    """Read records, totals, and metadata out of NSF award search bodies."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the records of the ``response.award`` list, in order."""
        return _award_records(body)

    def item(self, body: Any) -> dict[str, Any]:
        """Return the record of the by-id route.

        An unknown or malformed id answers an empty ``award`` list with
        HTTP 200, which raises :class:`NotFoundError`.
        """
        records = _award_records(body)
        if not records:
            raise NotFoundError("No award found for the requested id.", body=body)
        return records[0]

    def total(self, body: Any) -> int | None:
        """Return ``response.metadata.totalCount`` when it is an integer.

        Broad queries report a display cap of 10,000 instead of the true
        total, so a total of exactly 10,000 may mean "10,000 or more".
        """
        _raise_notifications(body)
        if not isinstance(body, dict):
            return None
        response = body.get("response")
        if not isinstance(response, dict):
            return None
        metadata = response.get("metadata")
        total = metadata.get("totalCount") if isinstance(metadata, dict) else None
        if isinstance(total, int) and not isinstance(total, bool):
            return total
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; the v1 API pages by offset and has no cursors."""
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope minus the record list."""
        if not isinstance(body, dict):
            return {}
        response = body.get("response")
        if not isinstance(response, dict):
            return {}
        return {key: value for key, value in response.items() if key != "award"}


__all__ = ["NsfAwardsUnwrapper"]
