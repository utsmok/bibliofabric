"""Behavior of the opt-in HTTP response cache in ``BaseApiClient``."""

import gzip
import sqlite3
import stat
import zlib
from hashlib import sha256

import httpx
import pytest

from bibliofabric import APIError
from bibliofabric.cache import (
    CacheEntry,
    MemoryCache,
    SqliteCache,
    cache_key,
    is_no_store,
)

from .conftest import BASE_URL, FakeSettings


class FakeClock:
    """Replaces ``bibliofabric.cache.epoch_now`` with a movable wall clock."""

    def __init__(self) -> None:
        self.now = 1_000_000.0

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> FakeClock:
    fake = FakeClock()
    # The clients call ``cache.epoch_now`` through the module, so one patch
    # covers the async and sync twins.
    monkeypatch.setattr("bibliofabric.cache.epoch_now", fake)
    return fake


def _recorded_status_codes(responses: list[httpx.Response]) -> list[int]:
    return [response.status_code for response in responses]


async def test_cache_fresh_hit_sends_no_second_request(httpx_mock, make_client, clock):
    httpx_mock.add_response(url=f"{BASE_URL}/works", json={"n": 1})
    client = make_client(settings=FakeSettings(cache_enabled=True))
    try:
        first = await client.request("GET", "works")
        second = await client.request("GET", "works")
    finally:
        await client.aclose()
    assert first.json() == {"n": 1}
    assert second.json() == {"n": 1}
    assert second.status_code == 200
    assert len(httpx_mock.get_requests()) == 1


async def test_gzipped_response_replays_from_the_cache(httpx_mock, make_client, clock):
    body = b'{"n": 1}'
    httpx_mock.add_response(
        url=f"{BASE_URL}/works",
        stream=httpx.ByteStream(gzip.compress(body)),
        headers={"Content-Encoding": "gzip", "Content-Type": "application/json"},
    )
    client = make_client(settings=FakeSettings(cache_enabled=True))
    try:
        await client.request("GET", "works")
        second = await client.request("GET", "works")
    finally:
        await client.aclose()
    assert second.json() == {"n": 1}
    assert "content-encoding" not in second.headers
    assert len(httpx_mock.get_requests()) == 1


async def test_default_settings_do_not_cache(httpx_mock, make_client):
    httpx_mock.add_response(url=f"{BASE_URL}/works", json={"n": 1})
    httpx_mock.add_response(url=f"{BASE_URL}/works", json={"n": 1})
    client = make_client()
    try:
        await client.request("GET", "works")
        await client.request("GET", "works")
    finally:
        await client.aclose()
    assert len(httpx_mock.get_requests()) == 2


async def test_stale_entry_revalidates_with_if_none_match(
    httpx_mock, make_client, clock
):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works", json={"n": 1}, headers={"ETag": '"v1"'}
    )
    httpx_mock.add_response(url=f"{BASE_URL}/works", status_code=304)
    client = make_client(settings=FakeSettings(cache_enabled=True, cache_ttl=600))
    try:
        first = await client.request("GET", "works")
        clock.advance(601)
        second = await client.request("GET", "works")
        # The 304 refreshed the entry, so the third call is a fresh hit.
        await client.request("GET", "works")
    finally:
        await client.aclose()
    assert first.json() == {"n": 1}
    assert second.status_code == 200
    assert second.json() == {"n": 1}
    requests = httpx_mock.get_requests()
    assert len(requests) == 2
    assert requests[1].headers["If-None-Match"] == '"v1"'


async def test_revalidation_200_replaces_the_entry(httpx_mock, make_client, clock):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works", json={"n": 1}, headers={"ETag": '"v1"'}
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works", json={"n": 2}, headers={"ETag": '"v2"'}
    )
    client = make_client(settings=FakeSettings(cache_enabled=True, cache_ttl=600))
    try:
        first = await client.request("GET", "works")
        clock.advance(601)
        second = await client.request("GET", "works")
        clock.advance(10)
        third = await client.request("GET", "works")
    finally:
        await client.aclose()
    assert first.json() == {"n": 1}
    assert second.json() == {"n": 2}
    assert third.json() == {"n": 2}
    requests = httpx_mock.get_requests()
    assert len(requests) == 2
    assert requests[1].headers["If-None-Match"] == '"v1"'


async def test_last_modified_revalidation(httpx_mock, make_client, clock):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works",
        json={"n": 1},
        headers={"Last-Modified": "Wed, 01 Jan 2025 00:00:00 GMT"},
    )
    httpx_mock.add_response(url=f"{BASE_URL}/works", status_code=304)
    client = make_client(settings=FakeSettings(cache_enabled=True, cache_ttl=600))
    try:
        await client.request("GET", "works")
        clock.advance(601)
        await client.request("GET", "works")
    finally:
        await client.aclose()
    requests = httpx_mock.get_requests()
    assert requests[1].headers["If-Modified-Since"] == "Wed, 01 Jan 2025 00:00:00 GMT"


async def test_no_store_is_never_stored(httpx_mock, make_client, clock):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works",
        json={"n": 1},
        headers={"Cache-Control": "no-store"},
    )
    httpx_mock.add_response(url=f"{BASE_URL}/works", json={"n": 1})
    client = make_client(settings=FakeSettings(cache_enabled=True, cache_ttl=600))
    try:
        await client.request("GET", "works")
        clock.advance(10)
        await client.request("GET", "works")
    finally:
        await client.aclose()
    assert len(httpx_mock.get_requests()) == 2


async def test_repeated_reads_do_not_restart_the_ttl(httpx_mock, make_client, clock):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works", json={"n": 1}, headers={"ETag": '"v1"'}
    )
    httpx_mock.add_response(url=f"{BASE_URL}/works", status_code=304)
    client = make_client(settings=FakeSettings(cache_enabled=True, cache_ttl=600))
    try:
        await client.request("GET", "works")
        for _ in range(4):
            clock.advance(100)
            await client.request("GET", "works")
        clock.advance(300)
        served = await client.request("GET", "works")
    finally:
        await client.aclose()
    assert served.status_code == 200
    assert served.json() == {"n": 1}
    requests = httpx_mock.get_requests()
    assert len(requests) == 2
    assert requests[1].headers["If-None-Match"] == '"v1"'


async def test_304_with_no_store_evicts_the_entry(httpx_mock, make_client, clock):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works", json={"n": 1}, headers={"ETag": '"v1"'}
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works",
        status_code=304,
        headers={"Cache-Control": "no-store"},
    )
    httpx_mock.add_response(url=f"{BASE_URL}/works", json={"n": 1})
    client = make_client(settings=FakeSettings(cache_enabled=True, cache_ttl=600))
    try:
        await client.request("GET", "works")
        clock.advance(601)
        second = await client.request("GET", "works")
        clock.advance(10)
        third = await client.request("GET", "works")
    finally:
        await client.aclose()
    assert second.json() == {"n": 1}
    assert third.json() == {"n": 1}
    assert len(httpx_mock.get_requests()) == 3


async def test_error_responses_are_not_cached(httpx_mock, make_client, clock):
    httpx_mock.add_response(url=f"{BASE_URL}/works", status_code=500, json={})
    httpx_mock.add_response(url=f"{BASE_URL}/works", json={"n": 1})
    client = make_client(
        settings=FakeSettings(cache_enabled=True, cache_ttl=600, max_retries=0)
    )
    try:
        with pytest.raises(APIError):
            await client.request("GET", "works")
        clock.advance(10)
        await client.request("GET", "works")
        clock.advance(10)
        third = await client.request("GET", "works")
    finally:
        await client.aclose()
    assert third.json() == {"n": 1}
    assert len(httpx_mock.get_requests()) == 2


async def test_non_get_methods_are_not_cached(httpx_mock, make_client, clock):
    httpx_mock.add_response(url=f"{BASE_URL}/works", json={"n": 1})
    httpx_mock.add_response(url=f"{BASE_URL}/works", json={"n": 1})
    client = make_client(settings=FakeSettings(cache_enabled=True, cache_ttl=600))
    try:
        await client.request("POST", "works", json={"q": 1})
        clock.advance(10)
        await client.request("POST", "works", json={"q": 1})
    finally:
        await client.aclose()
    assert len(httpx_mock.get_requests()) == 2


async def test_stream_responses_are_not_cached(httpx_mock, make_client, clock):
    httpx_mock.add_response(url=f"{BASE_URL}/dump", content=b"chunk-1")
    httpx_mock.add_response(url=f"{BASE_URL}/dump", content=b"chunk-2")
    client = make_client(settings=FakeSettings(cache_enabled=True, cache_ttl=600))
    try:
        async with client.stream("GET", "dump") as first:
            first_body = await first.aread()
        clock.advance(10)
        async with client.stream("GET", "dump") as second:
            second_body = await second.aread()
    finally:
        await client.aclose()
    assert first_body == b"chunk-1"
    assert second_body == b"chunk-2"
    assert len(httpx_mock.get_requests()) == 2


async def test_cache_key_excludes_credential_query_params(
    httpx_mock, make_client, clock, tmp_path
):
    cache = SqliteCache(tmp_path / "cache.sqlite3")
    httpx_mock.add_response(url=f"{BASE_URL}/works?api_key=sekrit-value", json={"n": 1})
    client = make_client(settings=FakeSettings(cache_ttl=600), cache=cache)
    try:
        await client.request("GET", "works", params={"api_key": "sekrit-value"})
    finally:
        await client.aclose()
    rows = cache._conn.execute("SELECT key, url, body FROM responses").fetchall()
    cache.close()
    assert len(rows) == 1
    stored_key, stored_url, stored_body = rows[0]
    assert "sekrit-value" not in stored_key
    assert "sekrit-value" not in stored_url
    assert "api_key=***" in stored_url
    assert zlib.decompress(stored_body) == b'{"n":1}'


async def test_different_api_keys_share_one_entry(httpx_mock, make_client, clock):
    httpx_mock.add_response(url=f"{BASE_URL}/works?api_key=key-a", json={"n": 1})
    client = make_client(settings=FakeSettings(cache_enabled=True, cache_ttl=600))
    try:
        first = await client.request("GET", "works", params={"api_key": "key-a"})
        second = await client.request("GET", "works", params={"api_key": "key-b"})
    finally:
        await client.aclose()
    assert first.json() == {"n": 1}
    assert second.json() == {"n": 1}
    assert len(httpx_mock.get_requests()) == 1


async def test_ttl_override_via_settings_sends_again_after_expiry(
    httpx_mock, make_client, clock
):
    httpx_mock.add_response(url=f"{BASE_URL}/works", json={"n": 1})
    httpx_mock.add_response(url=f"{BASE_URL}/works", json={"n": 1})
    client = make_client(settings=FakeSettings(cache_enabled=True, cache_ttl=1))
    try:
        await client.request("GET", "works")
        clock.advance(2)
        await client.request("GET", "works")
    finally:
        await client.aclose()
    assert len(httpx_mock.get_requests()) == 2


async def test_ttl_override_via_settings_keeps_entry_fresh(
    httpx_mock, make_client, clock
):
    httpx_mock.add_response(url=f"{BASE_URL}/works", json={"n": 1})
    client = make_client(settings=FakeSettings(cache_enabled=True, cache_ttl=604800))
    try:
        await client.request("GET", "works")
        clock.advance(2)
        await client.request("GET", "works")
    finally:
        await client.aclose()
    assert len(httpx_mock.get_requests()) == 1


async def test_listeners_skip_fresh_hits_and_see_the_304(
    httpx_mock, make_client, clock
):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works", json={"n": 1}, headers={"ETag": '"v1"'}
    )
    httpx_mock.add_response(url=f"{BASE_URL}/works", status_code=304)
    seen: list[httpx.Response] = []
    client = make_client(settings=FakeSettings(cache_enabled=True, cache_ttl=600))
    client.add_response_listener(seen.append)
    try:
        await client.request("GET", "works")
        assert _recorded_status_codes(seen) == [200]
        clock.advance(601)
        served = await client.request("GET", "works")
    finally:
        await client.aclose()
    assert served.status_code == 200
    assert served.json() == {"n": 1}
    assert _recorded_status_codes(seen) == [200, 304]


async def test_cache_hit_listener_sees_a_sanitized_request(
    httpx_mock, make_client, clock
):
    """A fresh hit calls the listener once, with credentials redacted."""
    httpx_mock.add_response(url=f"{BASE_URL}/works?api_key=sekrit", json={"n": 1})
    seen: list[httpx.Request] = []
    client = make_client(settings=FakeSettings(cache_enabled=True))
    client.add_cache_hit_listener(seen.append)
    try:
        credential_params = {"api_key": "sekrit"}
        credential_headers = {"Authorization": "Bearer tok"}
        await client.request(
            "GET", "works", params=credential_params, headers=credential_headers
        )
        assert seen == []
        await client.request(
            "GET", "works", params=credential_params, headers=credential_headers
        )
    finally:
        await client.aclose()
    assert len(seen) == 1
    request = seen[0]
    assert str(request.url) == f"{BASE_URL}/works?api_key=***"
    assert request.headers["authorization"] == "***"


async def test_cache_hit_listener_skips_revalidation(httpx_mock, make_client, clock):
    """A revalidated stale entry sends a request, so no cache-hit hook runs."""
    httpx_mock.add_response(
        url=f"{BASE_URL}/works", json={"n": 1}, headers={"ETag": '"v1"'}
    )
    httpx_mock.add_response(url=f"{BASE_URL}/works", status_code=304)
    seen: list[httpx.Request] = []
    client = make_client(settings=FakeSettings(cache_enabled=True, cache_ttl=600))
    client.add_cache_hit_listener(seen.append)
    try:
        await client.request("GET", "works")
        clock.advance(601)
        await client.request("GET", "works")
    finally:
        await client.aclose()
    assert seen == []


async def test_remove_cache_hit_listener_and_aclose_clears(
    httpx_mock, make_client, clock
):
    httpx_mock.add_response(url=f"{BASE_URL}/works", json={"n": 1})
    seen: list[httpx.Request] = []
    client = make_client(settings=FakeSettings(cache_enabled=True))
    client.add_cache_hit_listener(seen.append)
    client.remove_cache_hit_listener(seen.append)
    with pytest.raises(ValueError):
        client.remove_cache_hit_listener(seen.append)
    client.add_cache_hit_listener(seen.append)
    try:
        await client.request("GET", "works")
        await client.request("GET", "works")
    finally:
        await client.aclose()
    assert len(seen) == 1
    assert not client._cache_hit_listeners


async def test_sqlite_cache_persists_rows_with_wal_and_mode_0600(
    httpx_mock, make_client, clock, tmp_path
):
    path = tmp_path / "nested" / "cache.sqlite3"
    cache = SqliteCache(path)
    key = cache_key("GET", f"{BASE_URL}/works")
    cache.put(
        key,
        CacheEntry(
            url=f"{BASE_URL}/works",
            status=200,
            headers=(("Content-Type", "application/json"),),
            body=b'{"n":1}',
            etag='"v1"',
            last_modified=None,
            stored_at=clock.now,
            expires_at=clock.now + 600,
        ),
    )
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert cache._conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    blob = cache._conn.execute(
        "SELECT body FROM responses WHERE key = ?", (key,)
    ).fetchone()[0]
    assert blob != b'{"n":1}'
    assert zlib.decompress(blob) == b'{"n":1}'

    reopened = SqliteCache(path)
    entry = reopened.get(key)
    reopened.close()
    cache.close()
    assert entry is not None
    assert entry.body == b'{"n":1}'
    assert entry.etag == '"v1"'
    assert entry.headers == (("Content-Type", "application/json"),)


async def test_sqlite_cache_drops_a_corrupt_row(httpx_mock, tmp_path):
    path = tmp_path / "cache.sqlite3"
    cache = SqliteCache(path)
    key = cache_key("GET", f"{BASE_URL}/works")
    cache._conn.execute(
        "INSERT INTO responses"
        " (key, url, status, headers, body, etag, last_modified, stored_at, expires_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (key, f"{BASE_URL}/works", 200, "[]", b"not-zlib", None, None, 0.0, 1.0),
    )
    cache._conn.commit()
    assert cache.get(key) is None
    assert cache._conn.execute("SELECT count(*) FROM responses").fetchone()[0] == 0
    cache.close()


async def test_client_closes_a_cache_it_created_but_not_a_passed_one(
    httpx_mock, make_client, tmp_path
):
    path = tmp_path / "cache.sqlite3"
    httpx_mock.add_response(url=f"{BASE_URL}/works", json={"n": 1})
    owned_client = make_client(
        settings=FakeSettings(
            cache_enabled=True, cache_sqlite_path=str(path), cache_ttl=600
        )
    )
    try:
        await owned_client.request("GET", "works")
    finally:
        owned_cache = owned_client._cache
        await owned_client.aclose()
    assert owned_cache is not None
    with pytest.raises(sqlite3.ProgrammingError):
        owned_cache.get("x")

    passed = SqliteCache(tmp_path / "passed.sqlite3")
    httpx_mock.add_response(url=f"{BASE_URL}/works", json={"n": 2})
    borrowed_client = make_client(settings=FakeSettings(cache_ttl=600), cache=passed)
    try:
        await borrowed_client.request("GET", "works")
    finally:
        await borrowed_client.aclose()
    assert passed.get(cache_key("GET", f"{BASE_URL}/works")) is not None
    passed.close()


def test_is_no_store_parses_directives():
    assert is_no_store("no-store") is True
    assert is_no_store("max-age=60, No-Store") is True
    assert is_no_store("max-age=60") is False
    assert is_no_store(None) is False


def test_memory_cache_get_put_and_evict():
    cache = MemoryCache()
    key = cache_key("GET", "https://example.test/x")
    assert cache.get(key) is None
    entry = CacheEntry(
        url="https://example.test/x",
        status=200,
        headers=(),
        body=b"{}",
        etag=None,
        last_modified=None,
        stored_at=0.0,
        expires_at=10.0,
    )
    cache.put(key, entry)
    assert cache.get(key) is entry
    cache.evict(key)
    assert cache.get(key) is None
    cache.evict(key)  # no entry, no error


def test_cache_key_without_media_type_keeps_the_old_material():
    digest = sha256(b"GET https://example.test/works").hexdigest()
    assert cache_key("GET", "https://example.test/works") == digest


async def test_accept_override_gives_each_media_type_its_own_entry(
    httpx_mock, make_client, clock
):
    """Two negotiated requests for one URL with different Accept values
    must not share a cache entry (the DOI content-negotiation collision)."""
    httpx_mock.add_response(url=f"{BASE_URL}/doi/10.1/abc", json={"kind": "csl"})
    httpx_mock.add_response(url=f"{BASE_URL}/doi/10.1/abc", text="@article{a}")
    client = make_client(settings=FakeSettings(cache_enabled=True, cache_ttl=600))
    try:
        csl = await client.request(
            "GET",
            "doi/10.1/abc",
            headers={"Accept": "application/vnd.citationstyles.csl+json"},
        )
        bibtex = await client.request(
            "GET", "doi/10.1/abc", headers={"Accept": "application/x-bibtex"}
        )
    finally:
        await client.aclose()
    assert csl.json() == {"kind": "csl"}
    assert bibtex.text == "@article{a}"
    assert len(httpx_mock.get_requests()) == 2


async def test_same_accept_override_shares_one_entry(httpx_mock, make_client, clock):
    httpx_mock.add_response(url=f"{BASE_URL}/doi/10.1/abc", json={"kind": "csl"})
    client = make_client(settings=FakeSettings(cache_enabled=True, cache_ttl=600))
    try:
        await client.request(
            "GET",
            "doi/10.1/abc",
            headers={"Accept": "application/vnd.citationstyles.csl+json"},
        )
        second = await client.request(
            "GET",
            "doi/10.1/abc",
            headers={"Accept": "application/vnd.citationstyles.csl+json"},
        )
    finally:
        await client.aclose()
    assert second.json() == {"kind": "csl"}
    assert len(httpx_mock.get_requests()) == 1
