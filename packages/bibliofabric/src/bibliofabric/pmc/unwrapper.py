"""The unwrapper of the PMC ID Converter.

A successful answer is ``{"status": "ok", "response-date": "...", "request":
{...}, "records": [...]}``. A rejected request answers HTTP 400 with
``{"status": "error", "errors": [{"message": ..., "code": ...}], ...}`` and no
``records``. The HTTP error path raises before an unwrapper runs; the
``status`` check here covers an error envelope that arrives with another
status, so a rejected request never reads as an empty answer.
"""

from typing import Any

from bibliofabric.exceptions import APIError, NotFoundError


class IdConvUnwrapper:
    """Reads the ID Converter envelope."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the ``records`` of an answer.

        Raises:
            APIError: The body is not an ``ok`` envelope with a records list.
        """
        if not isinstance(body, dict):
            raise APIError(
                f"PMC ID Converter answer is not a JSON object but {type(body).__name__}",
                body=body,
            )
        if body.get("status") != "ok":
            raise APIError(
                "PMC ID Converter rejected the request: "
                f"{self._messages(body) or 'it gave no reason'}",
                body=body,
            )
        records = body.get("records")
        if not isinstance(records, list) or not all(
            isinstance(record, dict) for record in records
        ):
            raise APIError("PMC ID Converter answer has no records list", body=body)
        return records

    def item(self, body: Any) -> dict[str, Any]:
        """Return the first record of an answer.

        Raises:
            APIError: The body is not an ``ok`` envelope with a records list.
            NotFoundError: The answer holds no record.
        """
        records = self.results(body)
        if not records:
            raise NotFoundError(
                "PMC ID Converter returned no record for the requested id.",
                body=body,
            )
        return records[0]

    def total(self, body: Any) -> int | None:
        """Return ``None``; the converter reports no total."""
        del body
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; the converter pages not."""
        del body
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope minus the records (``status``, ``request``, ``response-date``)."""
        if not isinstance(body, dict):
            return {}
        return {key: value for key, value in body.items() if key != "records"}

    @staticmethod
    def _messages(body: dict[str, Any]) -> list[str]:
        """Return the error messages of an error envelope, as text."""
        errors = body.get("errors")
        if not isinstance(errors, list):
            return []
        messages: list[str] = []
        for error in errors:
            if isinstance(error, dict) and error.get("message") is not None:
                messages.append(str(error["message"]))
            else:
                messages.append(str(error))
        return messages


__all__ = ["IdConvUnwrapper"]
