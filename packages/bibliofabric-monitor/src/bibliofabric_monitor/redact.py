"""Redaction of credentials from URLs, params, and headers.

Every line the monitor writes goes through these helpers, so no key, token,
or mailto value reaches ``requests.jsonl``, logs, or excerpts.
"""

from collections.abc import Mapping
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

REDACTED = "[REDACTED]"

_PARAM_NAMES = frozenset({"api_key", "mailto", "key", "token", "access_token"})
_HEADER_NAMES = frozenset({"authorization", "x-api-key"})
_DROPPED_HEADERS = frozenset({"set-cookie"})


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
    """Return ``url`` with every credential query value replaced."""
    parts = urlsplit(url)
    if not parts.query:
        return url
    pairs = [
        (name, REDACTED if name.lower() in _PARAM_NAMES else value)
        for name, value in parse_qsl(parts.query, keep_blank_values=True)
    ]
    return urlunsplit(
        (parts.scheme, parts.netloc, parts.path, urlencode(pairs), parts.fragment)
    )
