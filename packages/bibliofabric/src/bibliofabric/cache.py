"""Opt-in HTTP response cache for :class:`~bibliofabric.BaseApiClient`.

Two storage backends ship: :class:`MemoryCache` keeps entries in a process
dictionary, and :class:`SqliteCache` keeps them in one SQLite database file,
so entries survive process restarts and are shared by concurrent processes.
Both implement the same small protocol (``get``, ``put``,
``evict``) and store the body of a successful ``GET`` under a key derived
from the request method, its credential-free URL, and any ``Accept`` override.

The cache is disabled unless a caller turns it on (a ``cache`` argument or
the ``cache_enabled`` setting). Nothing in this module contacts the network.
"""

import json
import os
import sqlite3
import threading
import time
import zlib
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from hashlib import sha256
from pathlib import Path
from typing import Protocol

from .utils import _SENSITIVE_HEADER_MARKERS

__all__ = [
    "CacheEntry",
    "MemoryCache",
    "ResponseCache",
    "SqliteCache",
    "cache_key",
    "compute_expires_at",
    "epoch_now",
    "extract_vary",
    "is_no_cache",
    "is_no_store",
    "parse_vary",
    "vary_matches",
]

_SENSITIVE_VARY_MARKERS = (*_SENSITIVE_HEADER_MARKERS, "client-id")


def epoch_now() -> float:
    """Return the wall-clock seconds used for every cache timestamp.

    Wall clock (not a monotonic clock) because SQLite entries are read by
    later processes, which share no monotonic timeline. Tests patch this
    function to travel in time.
    """
    return time.time()


def cache_key(method: str, url: str, media_type: str | None = None) -> str:
    """Return the cache key for a request method, its credential-free URL, and media type.

    The caller passes the sanitized URL (see
    :func:`bibliofabric.utils.sanitize_url`), so credentials in query
    parameters can reach neither the key nor the stored record. The key is a
    SHA-256 digest of ``"<METHOD> <url>"``, or of
    ``"<METHOD> <url> <media_type>"`` when the caller passes the ``Accept``
    value of a content-negotiated request, so two negotiated representations
    of one URL get their own entries. Requests without an ``Accept`` override
    keep the two-part key, so caches written before media-type support stay
    valid. Two callers that use different API keys for the same request share
    one entry, which is intentional.
    """
    material = f"{method.upper()} {url}"
    if media_type:
        material = f"{material} {media_type}"
    return sha256(material.encode()).hexdigest()


def is_no_store(cache_control: str | None) -> bool:
    """Whether a ``Cache-Control`` header value carries the ``no-store`` directive.

    Directive names are case-insensitive and comma-separated, as HTTP
    defines them. ``None`` (no header) is ``False``.
    """
    if cache_control is None:
        return False
    return any(
        directive.split("=", 1)[0].strip().lower() == "no-store"
        for directive in cache_control.split(",")
    )


def is_no_cache(cache_control: str | None) -> bool:
    """Whether a ``Cache-Control`` header value carries the ``no-cache`` directive.

    Matches both bare ``no-cache`` and field-qualified ``no-cache="..."``
    conservatively so callers revalidate before reusing the entry.
    """
    if cache_control is None:
        return False
    return any(
        directive.split("=", 1)[0].strip().lower() == "no-cache"
        for directive in cache_control.split(",")
    )


def _parse_max_age(cache_control: str | None) -> int | None:
    """Return non-negative integer ``max-age`` seconds, or ``None`` if absent/invalid."""
    if cache_control is None:
        return None
    for directive in cache_control.split(","):
        name, sep, raw_value = directive.partition("=")
        if name.strip().lower() != "max-age" or not sep:
            continue
        value = raw_value.strip()
        if value.isascii() and value.isdigit():
            return int(value)
    return None


def _parse_http_date(value: str | None) -> datetime | None:
    """Parse an HTTP-date header into a UTC-aware ``datetime``, or ``None``."""
    if value is None:
        return None
    try:
        parsed = parsedate_to_datetime(value.strip())
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def compute_expires_at(
    *,
    stored_at: float,
    default_ttl: float,
    cache_control: str | None = None,
    expires: str | None = None,
    date: str | None = None,
    last_modified: str | None = None,
) -> float:
    """Compute ``expires_at`` (wall-clock seconds) per RFC 9111 freshness rules.

    Precedence:

    1. ``Cache-Control: no-cache`` returns ``stored_at`` (always revalidate).
    2. Valid ``Cache-Control: max-age=<N>`` returns
       ``stored_at + min(N, default_ttl)``.
    3. ``Expires`` (when no valid ``max-age`` is present) returns
       ``stored_at + min(max(0, Expires - Date), default_ttl)``, using
       ``stored_at`` when ``Date`` is absent or invalid; unparseable
       ``Expires`` values such as ``0`` expire immediately.
    4. Heuristic freshness when valid ``Date`` and ``Last-Modified`` exist
       with ``Date > Last-Modified`` returns
       ``stored_at + min(0.1 * (Date - Last-Modified), default_ttl)``.
    5. Otherwise returns ``stored_at + default_ttl``.
    """
    if is_no_cache(cache_control):
        return stored_at
    max_age = _parse_max_age(cache_control)
    if max_age is not None:
        return stored_at + min(float(max_age), default_ttl)
    parsed_date = _parse_http_date(date)
    if expires is not None:
        parsed_expires = _parse_http_date(expires)
        if parsed_expires is None:
            return stored_at
        base = (
            parsed_date
            if parsed_date is not None
            else datetime.fromtimestamp(stored_at, tz=UTC)
        )
        lifetime = max(0.0, (parsed_expires - base).total_seconds())
        return stored_at + min(lifetime, default_ttl)
    parsed_last_modified = _parse_http_date(last_modified)
    if (
        parsed_date is not None
        and parsed_last_modified is not None
        and parsed_date > parsed_last_modified
    ):
        heuristic = 0.1 * (parsed_date - parsed_last_modified).total_seconds()
        return stored_at + min(heuristic, default_ttl)
    return stored_at + default_ttl


def _is_sensitive_header(name: str, extra_sensitive: Collection[str] = ()) -> bool:
    lowered = name.lower()
    if lowered in {item.lower() for item in extra_sensitive if item}:
        return True
    return any(marker in lowered for marker in _SENSITIVE_VARY_MARKERS)


def _header_value_map(
    headers: Mapping[str, str] | Iterable[tuple[str, str]],
) -> dict[str, str]:
    grouped: dict[str, list[str]] = {}
    if isinstance(headers, Mapping):
        for raw_name, raw_value in headers.items():
            grouped.setdefault(str(raw_name).lower(), []).append(str(raw_value).strip())
    else:
        for name, value in headers:
            grouped.setdefault(name.lower(), []).append(value.strip())
    return {name: ", ".join(values) for name, values in grouped.items()}


def parse_vary(
    vary_values: Iterable[str],
    *,
    sensitive_headers: Collection[str] = (),
) -> tuple[str, ...] | None:
    """Parse ``Vary`` headers into sorted unique lowercase header names.

    Returns ``None`` when ``Vary: *`` or a sensitive credential header (such
    as ``Authorization``, ``Cookie``, ``X-API-Key``, or ``Client-Id``) is
    listed, marking the response uncacheable. ``Accept-Encoding`` is ignored
    because bodies are stored decoded.
    """
    names: set[str] = set()
    for raw_value in vary_values:
        for token in raw_value.split(","):
            name = token.strip().lower()
            if not name or name == "accept-encoding":
                continue
            if name == "*" or _is_sensitive_header(name, sensitive_headers):
                return None
            names.add(name)
    return tuple(sorted(names))


def extract_vary(
    vary_values: Iterable[str],
    request_headers: Mapping[str, str] | Iterable[tuple[str, str]],
    *,
    sensitive_headers: Collection[str] = (),
) -> tuple[tuple[str, str], ...] | None:
    """Build sorted ``(lower_name, request_value)`` pairs for a ``Vary`` header.

    Returns ``None`` when ``Vary: *`` or a sensitive header prevents caching.
    Missing request headers are recorded as ``""``.
    """
    names = parse_vary(vary_values, sensitive_headers=sensitive_headers)
    if names is None:
        return None
    if not names:
        return ()
    values = _header_value_map(request_headers)
    return tuple((name, values.get(name, "")) for name in names)


def vary_matches(
    vary: tuple[tuple[str, str], ...],
    request_headers: Mapping[str, str] | Iterable[tuple[str, str]],
) -> bool:
    """Whether incoming ``request_headers`` match every stored ``Vary`` pair."""
    if not vary:
        return True
    values = _header_value_map(request_headers)
    return all(values.get(name, "") == expected for name, expected in vary)


@dataclass(frozen=True, slots=True)
class CacheEntry:
    """One stored response: the final ``200`` body of a successful ``GET``.

    ``url`` is the credential-free URL the key was derived from, kept so a
    database row identifies itself. ``headers`` preserves the full header
    list, duplicates included, in the order the server sent them.
    ``stored_at`` and ``expires_at`` are wall-clock seconds; a client treats
    an entry whose ``expires_at`` has passed as stale and revalidates it
    when the server sent ``ETag`` or ``Last-Modified``.
    """

    url: str
    status: int
    headers: tuple[tuple[str, str], ...]
    body: bytes
    etag: str | None
    last_modified: str | None
    stored_at: float
    expires_at: float
    vary: tuple[tuple[str, str], ...] = ()


class ResponseCache(Protocol):
    """Storage contract for cached responses; all methods are synchronous.

    Async clients call :class:`MemoryCache` directly on the event loop thread
    and every other cache on a worker thread. A custom implementation must
    therefore be thread-safe, and a ``sqlite3`` connection in it needs
    ``check_same_thread=False``.
    """

    def get(self, key: str) -> CacheEntry | None:
        """Return the entry stored under ``key``, or ``None`` when absent.

        A stored but expired entry is still returned; freshness is the
        caller's decision, because a stale entry can be revalidated.
        """
        ...

    def put(self, key: str, entry: CacheEntry) -> None:
        """Store ``entry`` under ``key``, replacing any entry already there."""
        ...

    def evict(self, key: str) -> None:
        """Drop the entry under ``key``, when one is there."""
        ...


class MemoryCache:
    """Response cache backed by one process dictionary.

    A thread lock guards the dictionary, so one cache can be shared by a
    client and its background threads. Entries die with the process.
    """

    def __init__(self) -> None:
        self._entries: dict[str, CacheEntry] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> CacheEntry | None:
        with self._lock:
            return self._entries.get(key)

    def put(self, key: str, entry: CacheEntry) -> None:
        with self._lock:
            self._entries[key] = entry

    def evict(self, key: str) -> None:
        with self._lock:
            self._entries.pop(key, None)


_SCHEMA = """
CREATE TABLE IF NOT EXISTS responses (
    key TEXT PRIMARY KEY,
    url TEXT NOT NULL,
    status INTEGER NOT NULL,
    headers TEXT NOT NULL,
    body BLOB NOT NULL,
    etag TEXT,
    last_modified TEXT,
    stored_at REAL NOT NULL,
    expires_at REAL NOT NULL,
    vary TEXT NOT NULL DEFAULT '[]'
)
"""

_SELECT_COLUMNS = (
    "url, status, headers, body, etag, last_modified, stored_at, expires_at, vary"
)


class SqliteCache:
    """Response cache backed by one SQLite database file.

    The database runs in WAL mode, so concurrent processes can read while
    one writes. The file is created with mode ``0600`` (an existing file is
    tightened to ``0600`` on open), because stored payloads are private to
    the caller. Bodies are zlib-compressed at rest. A row whose body does
    not decompress is dropped and reported as a miss; one corrupt entry
    never turns into an API error.

    Call :meth:`close` when the cache is no longer used; closing checkpoints
    the WAL into the main database file. The client closes a cache it built
    itself (from ``cache_enabled`` plus ``cache_sqlite_path``) on
    :meth:`~bibliofabric.BaseApiClient.aclose`; a cache instance passed to
    the constructor stays owned by the caller.
    """

    def __init__(self, path: str | os.PathLike[str]) -> None:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        descriptor = os.open(target, os.O_CREAT | os.O_RDWR, 0o600)
        try:
            os.fchmod(descriptor, 0o600)
        finally:
            os.close(descriptor)
        self._conn = sqlite3.connect(target, check_same_thread=False)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.execute(_SCHEMA)
        columns = {
            row[1]
            for row in self._conn.execute("PRAGMA table_info(responses)").fetchall()
        }
        if "vary" not in columns:
            self._conn.execute(
                "ALTER TABLE responses ADD COLUMN vary TEXT NOT NULL DEFAULT '[]'"
            )
        self._conn.commit()
        self._lock = threading.Lock()
        self._closed = False

    def close(self) -> None:
        """Close the database connection and checkpoint the WAL.

        A closed cache drops writes and evictions, because a worker thread of
        an async client can reach them after ``aclose()``.
        """
        with self._lock:
            self._closed = True
            self._conn.close()

    def _delete(self, key: str) -> None:
        if self._closed:
            return
        self._conn.execute("DELETE FROM responses WHERE key = ?", (key,))
        self._conn.commit()

    def get(self, key: str) -> CacheEntry | None:
        with self._lock:
            row = self._conn.execute(
                f"SELECT {_SELECT_COLUMNS} FROM responses WHERE key = ?", (key,)
            ).fetchone()
        if row is None:
            return None
        try:
            body = zlib.decompress(row[3])
        except zlib.error:
            with self._lock:
                self._delete(key)
            return None
        return CacheEntry(
            url=row[0],
            status=row[1],
            headers=tuple((name, value) for name, value in json.loads(row[2])),
            body=body,
            etag=row[4],
            last_modified=row[5],
            stored_at=row[6],
            expires_at=row[7],
            vary=tuple((name, value) for name, value in json.loads(row[8])),
        )

    def put(self, key: str, entry: CacheEntry) -> None:
        headers_json = json.dumps([list(pair) for pair in entry.headers])
        compressed_body = zlib.compress(entry.body)
        vary_json = json.dumps([list(pair) for pair in entry.vary])
        with self._lock:
            if self._closed:
                return
            self._conn.execute(
                "INSERT OR REPLACE INTO responses"
                " (key, url, status, headers, body, etag, last_modified,"
                "  stored_at, expires_at, vary)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    key,
                    entry.url,
                    entry.status,
                    headers_json,
                    compressed_body,
                    entry.etag,
                    entry.last_modified,
                    entry.stored_at,
                    entry.expires_at,
                    vary_json,
                ),
            )
            self._conn.commit()

    def evict(self, key: str) -> None:
        with self._lock:
            self._delete(key)
