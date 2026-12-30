"""Non-memory cache operations happen off the event loop (async-only; not twinned)."""

import asyncio
import threading
import time

import httpx

from bibliofabric import BaseApiClient, BaseApiSyncClient
from bibliofabric.cache import CacheEntry, MemoryCache, SqliteCache

from ._async.conftest import BASE_URL, FakeSettings, FakeUnwrapper


class _RecordingMemoryCache(MemoryCache):
    """MemoryCache subclass that records the calling thread of every method."""

    def __init__(self) -> None:
        super().__init__()
        self.threads: dict[str, list[int]] = {"get": [], "put": [], "evict": []}

    def get(self, key: str) -> CacheEntry | None:
        self.threads["get"].append(threading.get_ident())
        return super().get(key)

    def put(self, key: str, entry: CacheEntry) -> None:
        self.threads["put"].append(threading.get_ident())
        super().put(key, entry)

    def evict(self, key: str) -> None:
        self.threads["evict"].append(threading.get_ident())
        super().evict(key)


class _RecordingCustomCache:
    """Custom synchronous ResponseCache that records the calling thread."""

    def __init__(self) -> None:
        self._entries: dict[str, CacheEntry] = {}
        self.threads: dict[str, list[int]] = {"get": [], "put": [], "evict": []}

    def get(self, key: str) -> CacheEntry | None:
        self.threads["get"].append(threading.get_ident())
        return self._entries.get(key)

    def put(self, key: str, entry: CacheEntry) -> None:
        self.threads["put"].append(threading.get_ident())
        self._entries[key] = entry

    def evict(self, key: str) -> None:
        self.threads["evict"].append(threading.get_ident())
        self._entries.pop(key, None)


async def test_sqlite_cache_request_and_aclose_run_off_event_loop_without_stalling_timer(
    tmp_path, monkeypatch
):
    loop_thread = threading.get_ident()
    threads: dict[str, list[int]] = {"get": [], "put": [], "evict": [], "close": []}

    real_get = SqliteCache.get
    real_put = SqliteCache.put
    real_evict = SqliteCache.evict
    real_close = SqliteCache.close

    def spy_get(self: SqliteCache, key: str) -> CacheEntry | None:
        threads["get"].append(threading.get_ident())
        time.sleep(0.02)
        return real_get(self, key)

    def spy_put(self: SqliteCache, key: str, entry: CacheEntry) -> None:
        threads["put"].append(threading.get_ident())
        time.sleep(0.02)
        real_put(self, key, entry)

    def spy_evict(self: SqliteCache, key: str) -> None:
        threads["evict"].append(threading.get_ident())
        time.sleep(0.02)
        real_evict(self, key)

    def spy_close(self: SqliteCache) -> None:
        threads["close"].append(threading.get_ident())
        time.sleep(0.04)
        real_close(self)

    monkeypatch.setattr(SqliteCache, "get", spy_get)
    monkeypatch.setattr(SqliteCache, "put", spy_put)
    monkeypatch.setattr(SqliteCache, "evict", spy_evict)
    monkeypatch.setattr(SqliteCache, "close", spy_close)

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/evict-me"):
            if "If-None-Match" in request.headers:
                return httpx.Response(304, headers={"Cache-Control": "no-store"})
            return httpx.Response(
                200,
                json={"evict": True},
                headers={"ETag": '"v1"', "Cache-Control": "no-cache"},
            )
        return httpx.Response(200, json={"path": request.url.path})

    http_client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    db_path = tmp_path / "concurrent.sqlite3"
    client = BaseApiClient(
        base_url=BASE_URL,
        settings=FakeSettings(
            cache_enabled=True,
            cache_sqlite_path=str(db_path),
            cache_ttl=600,
            requests_per_second=10_000,
        ),
        unwrapper=FakeUnwrapper(),
        http_client=http_client,
    )

    ticks = 0
    stop = False

    async def timer_probe() -> None:
        nonlocal ticks
        while not stop:
            await asyncio.sleep(0.005)
            ticks += 1

    probe_task = asyncio.create_task(timer_probe())
    await asyncio.sleep(0)
    try:
        # Concurrent cache misses (get + put)
        miss_responses = await asyncio.gather(
            *(client.request("GET", f"works/{i}") for i in range(4))
        )
        assert [r.json() for r in miss_responses] == [
            {"path": f"/api/works/{i}"} for i in range(4)
        ]

        # Concurrent cache hits (get)
        hit_responses = await asyncio.gather(
            *(client.request("GET", f"works/{i}") for i in range(4))
        )
        assert [r.json() for r in hit_responses] == [
            {"path": f"/api/works/{i}"} for i in range(4)
        ]

        # Revalidation 304 with no-store triggers evict
        await client.request("GET", "evict-me")
        revalidated = await client.request("GET", "evict-me")
        assert revalidated.json() == {"evict": True}

        ticks_before_close = ticks
        await client.aclose()
        ticks_during_close = ticks - ticks_before_close
    finally:
        stop = True
        await probe_task
        await http_client.aclose()

    for op in ("get", "put", "evict", "close"):
        assert threads[op], f"expected {op} to be called"
        assert all(tid != loop_thread for tid in threads[op]), (
            f"expected SqliteCache.{op}() to run off the event loop thread"
        )
    # Blocking sleeps total > 100ms; the 5ms timer probe must keep ticking.
    assert ticks >= 5
    assert ticks_during_close >= 2


async def test_memory_cache_runs_on_event_loop_thread(httpx_mock):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works",
        json={"n": 1},
        headers={"ETag": '"v1"', "Cache-Control": "no-cache"},
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works",
        status_code=304,
        headers={"Cache-Control": "no-store"},
    )
    loop_thread = threading.get_ident()
    cache = _RecordingMemoryCache()
    client = BaseApiClient(
        base_url=BASE_URL,
        settings=FakeSettings(cache_ttl=600),
        unwrapper=FakeUnwrapper(),
        cache=cache,
    )
    try:
        await client.request("GET", "works")
        await client.request("GET", "works")
    finally:
        await client.aclose()

    for op in ("get", "put", "evict"):
        assert cache.threads[op], f"expected {op} to be called"
        assert all(tid == loop_thread for tid in cache.threads[op])


async def test_custom_response_cache_runs_off_event_loop_thread(httpx_mock):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works",
        json={"n": 1},
        headers={"ETag": '"v1"', "Cache-Control": "no-cache"},
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works",
        status_code=304,
        headers={"Cache-Control": "no-store"},
    )
    loop_thread = threading.get_ident()
    cache = _RecordingCustomCache()
    client = BaseApiClient(
        base_url=BASE_URL,
        settings=FakeSettings(cache_ttl=600),
        unwrapper=FakeUnwrapper(),
        cache=cache,
    )
    try:
        await client.request("GET", "works")
        await client.request("GET", "works")
    finally:
        await client.aclose()

    for op in ("get", "put", "evict"):
        assert cache.threads[op], f"expected {op} to be called"
        assert all(tid != loop_thread for tid in cache.threads[op])


def test_sync_client_runs_sqlite_cache_on_caller_thread(tmp_path, monkeypatch):
    caller_thread = threading.get_ident()
    threads: dict[str, list[int]] = {"get": [], "put": [], "close": []}

    real_get = SqliteCache.get
    real_put = SqliteCache.put
    real_close = SqliteCache.close

    def spy_get(self: SqliteCache, key: str) -> CacheEntry | None:
        threads["get"].append(threading.get_ident())
        return real_get(self, key)

    def spy_put(self: SqliteCache, key: str, entry: CacheEntry) -> None:
        threads["put"].append(threading.get_ident())
        real_put(self, key, entry)

    def spy_close(self: SqliteCache) -> None:
        threads["close"].append(threading.get_ident())
        real_close(self)

    monkeypatch.setattr(SqliteCache, "get", spy_get)
    monkeypatch.setattr(SqliteCache, "put", spy_put)
    monkeypatch.setattr(SqliteCache, "close", spy_close)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"ok": True})

    http_client = httpx.Client(transport=httpx.MockTransport(handler))
    client = BaseApiSyncClient(
        base_url=BASE_URL,
        settings=FakeSettings(
            cache_enabled=True,
            cache_sqlite_path=str(tmp_path / "sync.sqlite3"),
            cache_ttl=600,
        ),
        unwrapper=FakeUnwrapper(),
        http_client=http_client,
    )
    try:
        assert client.request("GET", "works").json() == {"ok": True}
        assert client.request("GET", "works").json() == {"ok": True}
    finally:
        client.close()
        http_client.close()

    for op in ("get", "put", "close"):
        assert threads[op], f"expected {op} to be called"
        assert all(tid == caller_thread for tid in threads[op])
