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
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Protocol

__all__ = [
    "CacheEntry",
    "MemoryCache",
    "ResponseCache",
    "SqliteCache",
    "cache_key",
    "epoch_now",
    "is_no_store",
]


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


class ResponseCache(Protocol):
    """Storage contract for cached responses; all methods are synchronous.

    SQLite operations are short, so async callers call a synchronous cache
    directly on the event loop thread; no wrapper thread is needed.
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
    expires_at REAL NOT NULL
)
"""

_SELECT_COLUMNS = (
    "url, status, headers, body, etag, last_modified, stored_at, expires_at"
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
        self._conn.commit()
        self._lock = threading.Lock()

    def close(self) -> None:
        """Close the database connection and checkpoint the WAL."""
        with self._lock:
            self._conn.close()

    def _delete(self, key: str) -> None:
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
        )

    def put(self, key: str, entry: CacheEntry) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO responses"
                " (key, url, status, headers, body, etag, last_modified,"
                "  stored_at, expires_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    key,
                    entry.url,
                    entry.status,
                    json.dumps([list(pair) for pair in entry.headers]),
                    zlib.compress(entry.body),
                    entry.etag,
                    entry.last_modified,
                    entry.stored_at,
                    entry.expires_at,
                ),
            )
            self._conn.commit()

    def evict(self, key: str) -> None:
        with self._lock:
            self._delete(key)
