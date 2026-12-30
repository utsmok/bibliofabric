"""Redaction of credentials from URLs, params, and headers.

Every line the monitor writes goes through these helpers, so no key, token,
or mailto value reaches ``requests.jsonl``, logs, or excerpts.
"""

import re
from collections.abc import Mapping
from urllib.parse import unquote, urlsplit, urlunsplit

REDACTED = "[REDACTED]"

_PARAM_NAMES = frozenset(
    {
        "api_key",
        "apikey",
        "mailto",
        "email",
        "key",
        "token",
        "access_token",
        "secret",
        "client_secret",
        "x-api-key",
    }
)
_SENSITIVE_HEADER_MARKERS = ("authorization", "token", "key", "secret", "cookie")
_DROPPED_HEADERS = frozenset({"set-cookie"})

_PARAM_PATTERN = "|".join(
    re.escape(name) for name in sorted(_PARAM_NAMES, key=len, reverse=True)
)
_MARKER_PATTERN = "|".join(
    re.escape(marker)
    for marker in sorted(_SENSITIVE_HEADER_MARKERS, key=len, reverse=True)
)
_HEADER_NAME_PATTERN = (
    rf"(?:(?:[A-Za-z0-9]+-)+[A-Za-z0-9]*(?:{_MARKER_PATTERN})[A-Za-z0-9-]*"
    rf"|[A-Za-z0-9]*(?:{_MARKER_PATTERN})[A-Za-z0-9]*-[A-Za-z0-9-]+"
    r"|authorization|cookie|apikey)"
)
# The userinfo ends at the last "@" before the path, as in urlsplit.
_URL_USERINFO_RE = re.compile(
    r"([A-Za-z][A-Za-z0-9+.-]*://)[^\s/?#'\"<>]+@(?=[^\s/?#@'\"<>])"
)
_QUERY_SECRET_RE = re.compile(
    rf"(?<![A-Za-z0-9_.-])({_PARAM_PATTERN})=([^&\s'\"<>)\]}},;]+)",
    re.IGNORECASE,
)
_AUTH_SCHEME_RE = re.compile(
    r"\b(Bearer|Basic)\s+([A-Za-z0-9._~+/=-]+)",
    re.IGNORECASE,
)
_HEADER_SECRET_RE = re.compile(
    rf"(?<![A-Za-z0-9_-])({_HEADER_NAME_PATTERN})(\s*[:=]\s*)([^&\s'\"<>)\]}},;]+)",
    re.IGNORECASE,
)


def redact_params(params: Mapping[str, str]) -> dict[str, str]:
    """Return a copy of ``params`` with credential values replaced."""
    return {
        name: REDACTED if name.lower() in _PARAM_NAMES else value
        for name, value in params.items()
    }


def redact_headers(headers: Mapping[str, str]) -> dict[str, str]:
    """Return a copy of ``headers`` with credentials replaced and cookies dropped."""
    result: dict[str, str] = {}
    for name, value in headers.items():
        lowered = name.lower()
        if lowered in _DROPPED_HEADERS:
            continue
        is_sensitive = any(marker in lowered for marker in _SENSITIVE_HEADER_MARKERS)
        result[name] = REDACTED if is_sensitive else value
    return result


def redact_url(url: str) -> str:
    """Return ``url`` with userinfo and credential query values replaced.

    Splits the raw query on ``&`` so non-secret parameters (for example
    ``page[size]=10``) keep their original encoding untouched.
    """
    parts = urlsplit(url)
    has_userinfo = parts.username is not None or parts.password is not None
    if not has_userinfo and not parts.query:
        return url
    netloc = parts.netloc
    if has_userinfo:
        _, _, hostport = netloc.rpartition("@")
        netloc = f"{REDACTED}@{hostport}"
    query = parts.query
    if query:
        segments: list[str] = []
        for segment in query.split("&"):
            if "=" in segment:
                name, _sep, _value = segment.partition("=")
                if unquote(name).lower() in _PARAM_NAMES:
                    segments.append(f"{name}={REDACTED}")
                    continue
            segments.append(segment)
        query = "&".join(segments)
    return urlunsplit((parts.scheme, netloc, parts.path, query, parts.fragment))


def redact_text(text: str) -> str:
    """Scrub URL userinfo, auth schemes, header tokens, and query params from ``text``."""
    scrubbed = _URL_USERINFO_RE.sub(rf"\1{REDACTED}@", text)
    scrubbed = _AUTH_SCHEME_RE.sub(rf"\1 {REDACTED}", scrubbed)
    scrubbed = _HEADER_SECRET_RE.sub(rf"\1\2{REDACTED}", scrubbed)
    return _QUERY_SECRET_RE.sub(rf"\1={REDACTED}", scrubbed)
