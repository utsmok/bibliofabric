"""Exception hierarchy for bibliofabric-family clients.

Every exception carries the ``httpx.Request``/``httpx.Response`` of the failed
call when they are available, and redacts credential query parameters from URLs
in its string form.
"""

import builtins
import json
from collections.abc import Collection
from typing import Any

import httpx
from pydantic import BaseModel, ValidationError as PydanticValidationError

from .utils import sanitize_url

_ERROR_BODY_KEYS = (
    "reason",
    "error",
    "message",
    "detail",
    "error_description",
    "title",
)
_MAX_BODY_SUMMARY_CHARS = 250


def attached_request(response: httpx.Response | None) -> httpx.Request | None:
    """Return the request that produced ``response``, or ``None`` when detached.

    A response built by hand, or a mock response, has no request, and reading
    ``response.request`` on it raises ``RuntimeError``. Pass the result as
    ``request=`` to :func:`validate_model` or to an exception constructor.
    """
    if response is None:
        return None
    try:
        return response.request
    except RuntimeError:
        return None


def _truncate(text: str, max_length: int = _MAX_BODY_SUMMARY_CHARS) -> str:
    compact = " ".join(text.split())
    if len(compact) <= max_length:
        return compact
    return f"{compact[: max_length - 3].rstrip()}..."


def _summarize_body(
    body: Any,
    response: httpx.Response | None = None,
    *,
    extra_params: Collection[str] = (),
) -> str | None:
    """Build a concise, sanitized summary of an upstream error body."""
    if isinstance(body, dict):
        parts: list[str] = []
        for key in _ERROR_BODY_KEYS:
            value = body.get(key)
            if value is None or value == "":
                continue
            if isinstance(value, str | int | float | bool):
                parts.append(f"{key}={value}")
            else:
                try:
                    encoded = json.dumps(
                        value, ensure_ascii=False, separators=(",", ":")
                    )
                except (TypeError, ValueError):
                    encoded = str(value)
                parts.append(f"{key}={encoded}")
        if parts:
            return _truncate(sanitize_url(", ".join(parts), extra_params=extra_params))
        if body:
            try:
                encoded = json.dumps(body, ensure_ascii=False, separators=(",", ":"))
            except (TypeError, ValueError):
                encoded = str(body)
            return _truncate(sanitize_url(encoded, extra_params=extra_params))
        return None
    if isinstance(body, str):
        stripped = body.strip()
        return (
            _truncate(sanitize_url(stripped, extra_params=extra_params))
            if stripped
            else None
        )
    if body is not None:
        try:
            encoded = json.dumps(body, ensure_ascii=False, separators=(",", ":"))
        except (TypeError, ValueError):
            encoded = str(body)
        return (
            _truncate(sanitize_url(encoded, extra_params=extra_params))
            if encoded
            else None
        )
    if response is not None:
        try:
            text = response.text.strip()
        except (httpx.ResponseNotRead, UnicodeDecodeError):
            return None
        if text:
            return _truncate(sanitize_url(text, extra_params=extra_params))
    return None


class BibliofabricError(Exception):
    """Base class for all bibliofabric errors."""

    def __init__(
        self,
        message: str,
        *,
        request: httpx.Request | None = None,
        response: httpx.Response | None = None,
        redacted_query_params: Collection[str] = (),
    ) -> None:
        super().__init__(message)
        self.message = message
        self.response = response
        self.request = request if request is not None else attached_request(response)
        self._redacted_query_params: frozenset[str] = frozenset(redacted_query_params)

    @property
    def status_code(self) -> int | None:
        """HTTP status code of the response, when available."""
        return self.response.status_code if self.response is not None else None

    def __str__(self) -> str:
        extra = self._redacted_query_params
        message = sanitize_url(self.message, extra_params=extra)
        request = attached_request(self.response) or self.request
        if self.response is not None:
            if request is not None:
                return (
                    f"{message} (status: {self.response.status_code}, "
                    f"URL: {sanitize_url(request.url, extra_params=extra)})"
                )
            return f"{message} (status: {self.response.status_code})"
        if request is not None:
            return f"{message} (URL: {sanitize_url(request.url, extra_params=extra)})"
        return message


class ConfigurationError(BibliofabricError):
    """The library was misconfigured (missing credentials, disabled feature)."""


class AuthError(BibliofabricError):
    """Authentication failed, e.g. 401/403 or fetching an OAuth token."""

    def __init__(
        self,
        message: str,
        *,
        body: Any = None,
        request: httpx.Request | None = None,
        response: httpx.Response | None = None,
        redacted_query_params: Collection[str] = (),
    ) -> None:
        super().__init__(
            message,
            request=request,
            response=response,
            redacted_query_params=redacted_query_params,
        )
        self.body = body

    def __str__(self) -> str:
        base = super().__str__()
        summary = _summarize_body(
            self.body, self.response, extra_params=self._redacted_query_params
        )
        return f"{base}: {summary}" if summary else base


class NetworkError(BibliofabricError):
    """A network failure occurred (DNS, connection refused, reset)."""


class TimeoutError(BibliofabricError, builtins.TimeoutError):
    """The request exceeded its timeout; also a builtin ``TimeoutError``."""


class APIError(BibliofabricError):
    """The API answered with an error status that has no dedicated subclass.

    ``body`` holds the parsed JSON error payload when the response body was
    JSON (for example OpenAlex's ``{"reason": "daily_budget"}``), else ``None``.
    """

    def __init__(
        self,
        message: str,
        *,
        body: Any = None,
        request: httpx.Request | None = None,
        response: httpx.Response | None = None,
        redacted_query_params: Collection[str] = (),
    ) -> None:
        super().__init__(
            message,
            request=request,
            response=response,
            redacted_query_params=redacted_query_params,
        )
        self.body = body

    def __str__(self) -> str:
        base = super().__str__()
        summary = _summarize_body(
            self.body, self.response, extra_params=self._redacted_query_params
        )
        return f"{base}: {summary}" if summary else base


class NotFoundError(APIError):
    """The API answered 404 Not Found."""


class WithheldError(NotFoundError):
    """The source holds the record and refuses to serve this representation.

    The record is not missing. Europe PMC answers a full-text route with an
    ``isOpenAccess="N"`` wrapper, and the supplementary files route with an
    ``errorBean`` document, for a record it is not allowed to hand out. The
    class subclasses :class:`NotFoundError`, so every existing caller that
    catches the 404 error keeps working.
    """


class BlockedError(APIError):
    """The source answered with a bot challenge instead of the record.

    AWS WAF answers HTTP 202 with an empty body when its challenge is armed
    (Harvard Dataverse does), and a bot wall answers HTTP 200, 403, or 405
    with a challenge page. The record is not missing and nothing is known about
    it, so catch this error apart from :class:`NotFoundError`.
    """


class RetiredApiError(APIError):
    """The API answered 410 Gone for a retired API version.

    The whole API version is gone, not one record: every request to it
    answers 410 with a pointer to its replacement. Clients subclass the
    error mapping to raise this instead of a generic :class:`APIError` and
    name the replacement surface in the message.
    """


class RateLimitError(APIError):
    """The API answered 429 Too Many Requests."""

    def __init__(
        self,
        message: str,
        *,
        body: Any = None,
        retry_after: float | None = None,
        request: httpx.Request | None = None,
        response: httpx.Response | None = None,
        redacted_query_params: Collection[str] = (),
    ) -> None:
        super().__init__(
            message,
            body=body,
            request=request,
            response=response,
            redacted_query_params=redacted_query_params,
        )
        self.retry_after = retry_after


class OaiRequestError(APIError):
    """An OAI-PMH repository answered with an ``error`` element.

    ``code`` holds the OAI-PMH error code (for example ``badArgument``) and
    ``oai_message`` holds the error text the repository sent. Codes with a
    dedicated mapping raise ``NotFoundError``, ``ConfigurationError``, or
    ``BadResumptionTokenError`` instead; this class covers the rest.
    """

    def __init__(
        self,
        code: str,
        message: str,
        *,
        request: httpx.Request | None = None,
        response: httpx.Response | None = None,
        redacted_query_params: Collection[str] = (),
    ) -> None:
        detail = f"{code}: {message}" if code and message else (code or message)
        super().__init__(
            (
                f"The OAI repository reported {detail}."
                if detail
                else "The OAI repository answered with an error element."
            ),
            request=request,
            response=response,
            redacted_query_params=redacted_query_params,
        )
        self.code = code
        self.oai_message = message


class BadResumptionTokenError(OaiRequestError):
    """The repository rejected the resumption token (``badResumptionToken``).

    Per OAI-PMH 2.0 section 3.5 the harvest is restartable: the caller can
    start the chain again from the first page.
    """


class QuotaExhaustedError(BibliofabricError):
    """The client refused to send a request because the quota is exhausted.

    Raised from the quota header hook, never from an upstream response: the
    ``X-RateLimit-*`` headers of an earlier response reported no remaining
    quota, and the reset lies beyond what the client will wait (or the
    ``quota_exceeded`` policy is ``"raise"``).
    """


class ValidationError(BibliofabricError):
    """A response record failed pydantic validation.

    Carries the raw payload (``raw``), the pydantic error (``error``) and the
    name of the model that rejected the payload (``model_name``).
    """

    def __init__(
        self,
        message: str,
        *,
        raw: Any,
        error: Exception,
        model_name: str | None = None,
        request: httpx.Request | None = None,
        response: httpx.Response | None = None,
        redacted_query_params: Collection[str] = (),
    ) -> None:
        super().__init__(
            message,
            request=request,
            response=response,
            redacted_query_params=redacted_query_params,
        )
        self.raw = raw
        self.error = error
        self.model_name = model_name


def _attach_response(
    error: BibliofabricError,
    response: httpx.Response,
    redacted_query_params: Collection[str],
) -> None:
    """Give ``error`` the request and response of the call that produced its body.

    An unwrapper reads only the parsed body, so the error it raises for a
    wrong envelope carries no HTTP context. The resource client that made the
    call adds it here. ``redacted_query_params`` are the client's secret query
    parameter names, so a credential stays out of the error text.
    """
    error.response = response
    error.request = error.request or attached_request(response)
    error._redacted_query_params = frozenset(redacted_query_params)


def validate_model[M: BaseModel](
    model: type[M],
    data: Any,
    *,
    request: httpx.Request | None = None,
    response: httpx.Response | None = None,
) -> M:
    """Validate ``data`` against ``model``, wrapping failures in :class:`ValidationError`."""
    try:
        return model.model_validate(data)
    except PydanticValidationError as error:
        raise ValidationError(
            f"Failed to validate {model.__name__}: {error}",
            raw=data,
            error=error,
            model_name=model.__name__,
            request=request,
            response=response,
        ) from error


__all__ = [
    "APIError",
    "AuthError",
    "attached_request",
    "BadResumptionTokenError",
    "BlockedError",
    "BibliofabricError",
    "ConfigurationError",
    "NetworkError",
    "NotFoundError",
    "OaiRequestError",
    "QuotaExhaustedError",
    "RateLimitError",
    "TimeoutError",
    "ValidationError",
    "WithheldError",
    "validate_model",
]
