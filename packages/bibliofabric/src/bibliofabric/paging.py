"""Pagination dialects and the generic page result.

A :class:`QueryDialect` describes how one API expresses paging, sorting, free
text search, and field selection. :class:`Page` is the uniform result of
``Resource.search()``.
"""

from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any

from .exceptions import ConfigurationError
from .filters import BoolParamStyle


@dataclass(frozen=True, slots=True)
class QueryDialect:
    """Declares the query parameter names and paging rules of an API.

    Set a parameter name to ``None`` when the API does not support the
    feature: ``page_size_param=None`` omits the page-size parameter (for
    example unpaged APIs such as OpenCitations), ``page_param=None`` means
    the API has no page numbers, ``offset_param`` routes paging through an
    offset instead, ``max_offset`` caps page/offset depth, and
    ``cursor_param`` enables cursor paging, which takes precedence over page
    and offset paging in ``iterate()``. Set ``cursor_start=None`` for APIs
    whose first cursor request omits the cursor parameter (e.g. token-based
    bulk search). Set ``cursor_header`` for APIs that carry the cursor in a
    request header instead of a query parameter; ``next_cursor_header``
    names the response header that carries the next cursor. Set
    ``min_page_size`` for APIs that reject page sizes under a floor;
    smaller requested sizes then clamp up to it, like ``max_page_size``
    clamps down. ``bool_param_style`` picks how booleans serialize as query
    parameters.
    """

    page_size_param: str | None = None
    max_page_size: int = 100
    min_page_size: int = 1
    """Smallest page size the API accepts; smaller requested sizes clamp up to it."""
    default_page_size: int = 25
    iterate_page_size: int | None = None
    """Page size ``iterate()`` uses when the caller passes none; falls back to ``default_page_size``."""
    count_page_size: int = 1
    """Page size ``count()`` requests (e.g. ``0`` for APIs supporting zero-row count queries)."""
    page_param: str | None = None
    page_start: int = 1
    offset_param: str | None = None
    max_offset: int | None = None
    """Maximum allowed offset for page/offset paging; ``None`` means unbounded."""
    window_cap: int | None = None
    """Records-served window for page/offset paging: ``offset + page_size`` must
    stay within it. ``None`` falls back to the plain ``max_offset`` rule. Set
    it for APIs that cap the whole window, not the start offset alone."""
    cursor_param: str | None = None
    cursor_start: str | None = None
    cursor_header: str | None = None
    """Request header that carries the cursor instead of a query parameter.

    Set it for APIs that page through a request header (Figshare's
    ``X-Cursor``): ``iterate()`` then walks cursors sent in that header, and
    the cursor never appears as a query parameter or body key. Takes
    precedence over ``cursor_param`` placement.
    """
    next_cursor_header: str | None = None
    """Response header that carries the next cursor.

    When set, ``_next_cursor`` reads the cursor from this response header and
    falls back to the body when the header is absent or blank, so APIs that
    stop sending the header on the last page exhaust the walk naturally.
    """
    sort_param: str | None = None
    query_param: str | None = None
    select_param: str | None = None
    bool_param_style: BoolParamStyle = "true_false"
    """How booleans serialize as query parameters: ``"true_false"`` or ``"one_zero"``."""

    def __post_init__(self) -> None:
        if self.max_page_size <= 0:
            raise ConfigurationError(
                f"QueryDialect.max_page_size must be positive, got {self.max_page_size}."
            )
        if self.min_page_size <= 0:
            raise ConfigurationError(
                f"QueryDialect.min_page_size must be positive, got {self.min_page_size}."
            )
        if self.min_page_size > self.max_page_size:
            raise ConfigurationError(
                f"QueryDialect.min_page_size must be at most max_page_size "
                f"({self.max_page_size}), got {self.min_page_size}."
            )
        if not self.min_page_size <= self.default_page_size <= self.max_page_size:
            raise ConfigurationError(
                f"QueryDialect.default_page_size must be between "
                f"{self.min_page_size} and "
                f"{self.max_page_size}, got {self.default_page_size}."
            )
        if (
            self.iterate_page_size is not None
            and not self.min_page_size <= self.iterate_page_size <= self.max_page_size
        ):
            raise ConfigurationError(
                f"QueryDialect.iterate_page_size must be between "
                f"{self.min_page_size} and "
                f"{self.max_page_size}, got {self.iterate_page_size}."
            )
        if (
            self.count_page_size != 0
            and not self.min_page_size <= self.count_page_size <= self.max_page_size
        ):
            raise ConfigurationError(
                f"QueryDialect.count_page_size must be 0 or between "
                f"{self.min_page_size} and "
                f"{self.max_page_size}, got {self.count_page_size}."
            )
        if self.max_offset is not None and self.max_offset <= 0:
            raise ConfigurationError(
                f"QueryDialect.max_offset must be positive, got {self.max_offset}."
            )


@dataclass(frozen=True, slots=True)
class Page[E]:
    """Uniform result envelope for ``Resource.search()``.

    Iterating a page or taking its ``len()`` uses ``results``, so
    ``for work in page:`` walks the records of this page.
    """

    results: list[E]
    total: int | None = None
    next_cursor: str | None = None
    page: int | None = None
    meta: dict[str, Any] = field(default_factory=dict)
    """The raw envelope minus the results, for API extras such as facets."""

    def __iter__(self) -> Iterator[E]:
        return iter(self.results)

    def __len__(self) -> int:
        return len(self.results)


def parse_link_header(value: str | None) -> dict[str, str]:
    """Map the ``rel`` tokens of an RFC 5988 ``Link`` header to their URLs.

    Each ``<url>; rel="next last"`` entry registers every space-separated
    token of its ``rel`` parameter under the entry's URL; when a token
    repeats across entries, the first entry wins. ``None``, an empty value,
    or entries without a ``<url>`` and ``rel`` pair contribute nothing, so an
    unparsable value returns ``{}``.
    """
    links: dict[str, str] = {}
    if value is None or not value.strip():
        return links
    for entry in _split_link_entries(value):
        if not entry.startswith("<"):
            continue
        end = entry.find(">")
        if end == -1:
            continue
        url = entry[1:end].strip()
        rel = _link_rel(entry[end + 1 :])
        if not url or rel is None:
            continue
        for token in rel.split():
            links.setdefault(token.lower(), url)
    return links


def _split_link_entries(value: str) -> list[str]:
    """Split a ``Link`` header on commas outside ``<...>`` and quoted values."""
    entries: list[str] = []
    current: list[str] = []
    depth = 0
    in_quotes = False
    escaped = False
    for char in value:
        if escaped:
            escaped = False
            current.append(char)
            continue
        if in_quotes and char == "\\":
            escaped = True
            current.append(char)
            continue
        if not in_quotes:
            if char == "<":
                depth += 1
            elif char == ">":
                depth = max(depth - 1, 0)
        if depth == 0 and char == '"':
            in_quotes = not in_quotes
        if char == "," and depth == 0 and not in_quotes:
            entries.append("".join(current).strip())
            current = []
        else:
            current.append(char)
    tail = "".join(current).strip()
    if tail:
        entries.append(tail)
    return entries


def _link_rel(params: str) -> str | None:
    """Return the ``rel`` parameter of one ``Link`` entry, or ``None``."""
    parts: list[str] = []
    current: list[str] = []
    in_quotes = False
    escaped = False
    for char in params:
        if escaped:
            escaped = False
            current.append(char)
            continue
        if in_quotes and char == "\\":
            escaped = True
            current.append(char)
            continue
        if char == '"':
            in_quotes = not in_quotes
        if char == ";" and not in_quotes:
            parts.append("".join(current))
            current = []
        else:
            current.append(char)
    parts.append("".join(current))
    for param in parts:
        name, sep, token = param.partition("=")
        if sep and name.strip().lower() == "rel":
            return token.strip().strip('"')
    return None


__all__ = ["Page", "QueryDialect", "parse_link_header"]
