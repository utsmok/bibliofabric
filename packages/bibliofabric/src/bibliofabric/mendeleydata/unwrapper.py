"""Mendeley Data implementation of bibliofabric's ``ResponseUnwrapper`` protocol.

The JSON routes of the public API answer without an envelope: a single
dataset is a JSON object, and the version, file, and folder lists are JSON
arrays. There is no total and no cursor.

The API reports an error in the body of an HTTP 200 answer, for example
``{"error": 404}`` or ``{"error": {"message": "...", "status": 404}}``.
:func:`envelope_error` turns such a body into the bibliofabric error of the
status it names; the client calls it on every response, so no reader
mistakes an error body for an empty list or an empty record.

This module does no I/O, so it lives outside ``_async/`` and has no sync
twin; both client variants import the same functions.
"""

from collections.abc import Collection
from http import HTTPStatus
from typing import Any

import httpx

from bibliofabric.exceptions import (
    APIError,
    AuthError,
    BibliofabricError,
    ConfigurationError,
    NotFoundError,
    RateLimitError,
    WithheldError,
)

#: Status of "Unavailable For Legal Reasons": the OpenAPI document lists it
#: for a dataset under embargo or blocked.
_UNAVAILABLE_FOR_LEGAL_REASONS = 451


def _error_status(body: Any) -> tuple[int | None, str | None]:
    """Return the status and message of an error body, or ``(None, None)``."""
    if not isinstance(body, dict):
        return None, None
    error = body.get("error")
    if isinstance(error, int) and not isinstance(error, bool):
        return error, None
    if isinstance(error, dict):
        status = error.get("status")
        message = error.get("message")
        if isinstance(status, int) and not isinstance(status, bool):
            return status, message if isinstance(message, str) else None
    return None, None


def envelope_error(
    body: Any,
    *,
    response: httpx.Response | None = None,
    redacted_query_params: Collection[str] = (),
) -> BibliofabricError | None:
    """Return the error that an HTTP 200 error body of Mendeley Data stands for.

    ``None`` when ``body`` is not an error body. A body that names status 404
    raises :class:`NotFoundError`, 451 :class:`WithheldError` (embargo or
    blocked), 429 :class:`RateLimitError`, 401 and 403 :class:`AuthError`,
    400 :class:`ConfigurationError` (a rejected request, such as the files
    route without ``folder_id`` and ``version``), and any other status
    :class:`APIError`. The error carries the body and, when given, the
    response of the call.
    """
    status, message = _error_status(body)
    if status is None:
        return None
    text = f"Mendeley Data answered HTTP 200 with an error body for status {status}"
    if message:
        text += f": {message}"
    if status == HTTPStatus.NOT_FOUND:
        return NotFoundError(
            text,
            body=body,
            response=response,
            redacted_query_params=redacted_query_params,
        )
    if status == _UNAVAILABLE_FOR_LEGAL_REASONS:
        return WithheldError(
            text,
            body=body,
            response=response,
            redacted_query_params=redacted_query_params,
        )
    if status == HTTPStatus.TOO_MANY_REQUESTS:
        return RateLimitError(
            text,
            body=body,
            response=response,
            redacted_query_params=redacted_query_params,
        )
    if status in (HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN):
        return AuthError(
            text,
            body=body,
            response=response,
            redacted_query_params=redacted_query_params,
        )
    if status == HTTPStatus.BAD_REQUEST:
        return ConfigurationError(
            text, response=response, redacted_query_params=redacted_query_params
        )
    return APIError(
        text,
        body=body,
        response=response,
        redacted_query_params=redacted_query_params,
    )


class MendeleyDataUnwrapper:
    """Extracts records from the unwrapped JSON of Mendeley Data."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the records of a list route, which answers a bare JSON array.

        Raises:
            APIError: The body is not a JSON array.
        """
        if not isinstance(body, list):
            raise APIError(
                "Mendeley Data list route answered "
                f"{type(body).__name__} instead of a JSON array.",
                body=body,
            )
        return [record for record in body if isinstance(record, dict)]

    def item(self, body: Any) -> dict[str, Any]:
        """Return the record itself; single routes answer without an envelope.

        Raises:
            APIError: The body is not a JSON object.
        """
        if not isinstance(body, dict):
            raise APIError(
                "Mendeley Data route answered "
                f"{type(body).__name__} instead of a JSON object.",
                body=body,
            )
        return body

    def total(self, body: Any) -> int | None:
        """Return ``None``; no route reports a total."""
        del body
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; no route pages with a cursor."""
        del body
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return an empty mapping; there is no envelope to keep."""
        del body
        return {}


__all__ = ["MendeleyDataUnwrapper", "envelope_error"]
