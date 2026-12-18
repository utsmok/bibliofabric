"""Protocol for unwrapping API-specific response envelopes.

A client implements :class:`ResponseUnwrapper` to teach bibliofabric how to
navigate its API's JSON: where the result records live, how to read a single
item, the total count, the next cursor, and the remaining envelope metadata.
:class:`JsonApiUnwrapper` is a ready-made implementation for JSON:API servers.
"""

from typing import Any, Protocol
from urllib.parse import parse_qs, urlsplit

from .exceptions import APIError


def _type_of(body: Any) -> str:
    """Return the type name of a body, for error messages."""
    return type(body).__name__


def require_list(body: Any, source: str, *path: str) -> list[Any]:
    """Return the list at ``*path`` of a dict body, or raise :class:`APIError`.

    Use it in a ``results`` unwrapper when the upstream always carries the
    key, even on an empty result: a page whose envelope key is missing or
    not a list is a malformed or throttled answer, and reading it as an
    empty list would silently shrink the search to zero records. The
    resource client's unwrap context attaches the request and response of
    the call to the raised error.
    """
    node = body
    if not path:
        if not isinstance(node, list):
            raise APIError(
                f"Expected a JSON array from {source}, got {_type_of(body)}."
            )
        return node
    for depth, key in enumerate(path):
        value = node.get(key) if isinstance(node, dict) else None
        wanted = list if depth == len(path) - 1 else dict
        if not isinstance(value, wanted):
            keys = ".".join(path)
            raise APIError(
                f"Expected a search envelope with a {keys} list from "
                f"{source}, got {_type_of(body)}."
            )
        node = value
    return node


def require_any_list(body: Any, source: str, *paths: tuple[str, ...]) -> list[Any]:
    """Return the first of ``*paths`` that resolves to a list in ``body``.

    For APIs whose routes answer with one known envelope out of several: a
    body that matches none of them raises :class:`APIError` instead of
    reading as an empty page. An empty list under a matching key returns
    normally, so legitimate empty results stay empty.
    """
    for path in paths:
        node = body
        matched = True
        for depth, key in enumerate(path):
            value = node.get(key) if isinstance(node, dict) else None
            wanted = list if depth == len(path) - 1 else dict
            if not isinstance(value, wanted):
                matched = False
                break
            node = value
        if matched:
            return node
    names = " or ".join(".".join(path) for path in paths)
    raise APIError(
        f"Expected a search envelope with a {names} list from {source}, "
        f"got {_type_of(body)}."
    )


class ResponseUnwrapper(Protocol):
    """Extracts results, totals, cursors, and metadata from an API response."""

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the list of raw result records in a search/list response."""
        ...

    def item(self, body: Any) -> dict[str, Any]:
        """Return the raw record for a single-entity response."""
        ...

    def total(self, body: Any) -> int | None:
        """Return the total number of matching records, or ``None`` if unknown."""
        ...

    def next_cursor(self, body: Any) -> str | None:
        """Return the cursor for the next page, or ``None`` on the last page."""
        ...

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope minus the results (facets, group-by, headers)."""
        ...


class JsonApiUnwrapper:
    """Read a JSON:API envelope (``data``, ``meta``, ``links``).

    Args:
        cursor_param: Name of the cursor query parameter that ``links.next``
            carries on later pages (``"page[cursor]"`` for DataCite).

    Records are the raw JSON:API resource objects (``id``, ``type``,
    ``attributes``, ``relationships``); a client that models flat records
    subclasses this and reshapes them. The total is ``meta.total``, and
    :meth:`meta` returns the rest of the envelope (``meta``, ``links``,
    ``included``).
    """

    def __init__(self, cursor_param: str = "page[cursor]") -> None:
        self._cursor_param = cursor_param

    def _data(self, body: Any) -> Any:
        return body.get("data") if isinstance(body, dict) else None

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the ``data`` members that are objects, in order.

        A JSON:API collection always carries ``data``, even when it is
        empty, so a body without a ``data`` list is a malformed answer and
        raises :class:`APIError` instead of reading as an empty page. Some
        JSON:API routes answer a single object in ``data`` instead of a
        list; such an answer holds no list records and reads as ``[]``.
        The members are returned as they arrived, so a malformed member
        reaches validation instead of vanishing.
        """
        data = body.get("data") if isinstance(body, dict) else None
        if isinstance(data, dict):
            return []
        return require_list(body, "the JSON:API API", "data")

    def item(self, body: Any) -> dict[str, Any]:
        """Return the single ``data`` object, or ``{}`` when it is not one."""
        data = self._data(body)
        return data if isinstance(data, dict) else {}

    def total(self, body: Any) -> int | None:
        """Return ``meta.total`` when it is an integer."""
        meta = body.get("meta") if isinstance(body, dict) else None
        total = meta.get("total") if isinstance(meta, dict) else None
        if isinstance(total, int) and not isinstance(total, bool):
            return total
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return the cursor query parameter value of ``links.next``, if any.

        ``links.next`` may be a URL string or a JSON:API link object such as
        ``{"href": "<url>"}`` (JSON:API 1.1); both forms are read.
        """
        links = body.get("links") if isinstance(body, dict) else None
        next_url = links.get("next") if isinstance(links, dict) else None
        if isinstance(next_url, dict):
            next_url = next_url.get("href")
        if not isinstance(next_url, str):
            return None
        values = parse_qs(urlsplit(next_url).query).get(self._cursor_param, [])
        return values[0] if values and values[0] else None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return the envelope minus ``data``."""
        if not isinstance(body, dict):
            return {}
        return {key: value for key, value in body.items() if key != "data"}


class NullUnwrapper:
    """Unwrapper for APIs whose JSON body is already the record or record list.

    Use it when a client reads responses directly and ships no envelope logic:
    ``item`` returns the body, ``results`` returns the body's members when it
    is a list, kept as they arrived so a malformed record reaches validation
    instead of vanishing (a non-list body is a malformed answer and raises
    :class:`APIError`), and ``total``, ``next_cursor``, and ``meta``
    report nothing. ``BaseApiClient`` defaults to it, so clients without an
    envelope pass no ``unwrapper=`` at all.
    """

    def item(self, body: Any) -> dict[str, Any]:
        """Return the body when it is an object, else ``{}``."""
        return body if isinstance(body, dict) else {}

    def results(self, body: Any) -> list[dict[str, Any]]:
        """Return the body's members as they arrived; a non-list body raises :class:`APIError`.

        Non-dict members are kept so model validation or ``on_error`` sees
        the malformed record, matching the JSON:API unwrappers' principle.
        """
        if not isinstance(body, list):
            raise APIError(f"Expected a JSON array of records, got {_type_of(body)}.")
        return list(body)

    def total(self, body: Any) -> int | None:
        """Return ``None``; a flat body carries no total."""
        return None

    def next_cursor(self, body: Any) -> str | None:
        """Return ``None``; a flat body carries no cursor."""
        return None

    def meta(self, body: Any) -> dict[str, Any]:
        """Return ``{}``; a flat body carries no envelope metadata."""
        return {}


__all__ = [
    "JsonApiUnwrapper",
    "NullUnwrapper",
    "ResponseUnwrapper",
    "require_any_list",
    "require_list",
]
