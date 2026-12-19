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
_HEADER_NAMES = frozenset(
    {
        "authorization",
        "x-api-key",
        "api-key",
        "x-apikey",
        "x-auth-token",
        "cookie",
    }
)
_DROPPED_HEADERS = frozenset({"set-cookie"})

_PARAM_PATTERN = "|".join(
    re.escape(name) for name in sorted(_PARAM_NAMES, key=len, reverse=True)
)
_HEADER_PATTERN = "|".join(
    re.escape(name) for name in sorted(_HEADER_NAMES, key=len, reverse=True)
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
    rf"(?<![A-Za-z0-9_-])({_HEADER_PATTERN})(\s*[:=]\s*)([^\s'\"<>)\]}},;]+)",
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
        result[name] = REDACTED if lowered in _HEADER_NAMES else value
    return result


def redact_url(url: str) -> str:
    """Return ``url`` with every credential query value replaced.

    Splits the raw query on ``&`` so non-secret parameters (for example
    ``page[size]=10``) keep their original encoding untouched.
    """
    parts = urlsplit(url)
    if not parts.query:
        return url
    segments: list[str] = []
    for segment in parts.query.split("&"):
        if "=" in segment:
            name, _sep, _value = segment.partition("=")
            if unquote(name).lower() in _PARAM_NAMES:
                segments.append(f"{name}={REDACTED}")
                continue
        segments.append(segment)
    return urlunsplit(
        (parts.scheme, parts.netloc, parts.path, "&".join(segments), parts.fragment)
    )


def redact_text(text: str) -> str:
    """Scrub credential query params, auth schemes, and header tokens from ``text``."""
    scrubbed = _AUTH_SCHEME_RE.sub(rf"\1 {REDACTED}", text)
    scrubbed = _HEADER_SECRET_RE.sub(rf"\1\2{REDACTED}", scrubbed)
    return _QUERY_SECRET_RE.sub(rf"\1={REDACTED}", scrubbed)
