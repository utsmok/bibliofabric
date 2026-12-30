"""Behavior of the opt-in HTTP response cache in ``BaseApiClient``."""

import gzip
import json
import sqlite3
import stat
import zlib
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime
from hashlib import sha256

import httpx
import pytest

from bibliofabric import APIError
from bibliofabric.cache import (
    CacheEntry,
    MemoryCache,
    SqliteCache,
    cache_key,
    compute_expires_at,
    extract_vary,
    is_no_cache,
    is_no_store,
    vary_matches,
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


async def test_vary_star_never_stores(httpx_mock, make_client, clock):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works",
        json={"n": 1},
        headers={"Vary": "*"},
    )
    httpx_mock.add_response(url=f"{BASE_URL}/works", json={"n": 2})
    client = make_client(settings=FakeSettings(cache_enabled=True, cache_ttl=600))
    try:
        first = await client.request("GET", "works")
        second = await client.request("GET", "works")
    finally:
        await client.aclose()
    assert first.json() == {"n": 1}
    assert second.json() == {"n": 2}
    assert len(httpx_mock.get_requests()) == 2


async def test_vary_named_header_hits_on_match_and_misses_on_diff(
    httpx_mock, make_client, clock
):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works",
        json={"lang": "en"},
        headers={"Vary": "Accept-Language"},
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works",
        json={"lang": "fr"},
        headers={"Vary": "Accept-Language"},
    )
    client = make_client(settings=FakeSettings(cache_enabled=True, cache_ttl=600))
    try:
        first = await client.request("GET", "works", headers={"Accept-Language": "en"})
        second = await client.request("GET", "works", headers={"Accept-Language": "en"})
        third = await client.request("GET", "works", headers={"Accept-Language": "fr"})
    finally:
        await client.aclose()
    assert first.json() == {"lang": "en"}
    assert second.json() == {"lang": "en"}
    assert third.json() == {"lang": "fr"}
    assert len(httpx_mock.get_requests()) == 2


async def test_vary_accept_encoding_is_ignored(httpx_mock, make_client, clock):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works",
        json={"n": 1},
        headers={"Vary": "Accept-Encoding"},
    )
    client = make_client(settings=FakeSettings(cache_enabled=True, cache_ttl=600))
    try:
        await client.request("GET", "works", headers={"Accept-Encoding": "gzip"})
        second = await client.request("GET", "works", headers={"Accept-Encoding": "br"})
    finally:
        await client.aclose()
    assert second.json() == {"n": 1}
    assert len(httpx_mock.get_requests()) == 1


@pytest.mark.parametrize(
    "header_name",
    ["Authorization", "Cookie", "X-API-Key", "Client-Id"],
)
async def test_vary_sensitive_header_is_never_stored(
    httpx_mock, make_client, clock, header_name
):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works",
        json={"n": 1},
        headers={"Vary": header_name},
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works",
        json={"n": 2},
        headers={"Vary": header_name},
    )
    cache = MemoryCache()
    client = make_client(settings=FakeSettings(cache_ttl=600), cache=cache)
    try:
        await client.request("GET", "works", headers={header_name: "super-secret"})
        second = await client.request(
            "GET", "works", headers={header_name: "super-secret"}
        )
    finally:
        await client.aclose()
    assert second.json() == {"n": 2}
    assert cache.get(cache_key("GET", f"{BASE_URL}/works")) is None


async def test_no_cache_stores_immediately_stale_and_revalidates(
    httpx_mock, make_client, clock
):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works",
        json={"n": 1},
        headers={"Cache-Control": "no-cache, max-age=300", "ETag": '"v1"'},
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works",
        status_code=304,
        headers={"Cache-Control": "no-cache"},
    )
    client = make_client(settings=FakeSettings(cache_enabled=True, cache_ttl=600))
    try:
        first = await client.request("GET", "works")
        second = await client.request("GET", "works")
    finally:
        await client.aclose()
    assert first.json() == {"n": 1}
    assert second.json() == {"n": 1}
    requests = httpx_mock.get_requests()
    assert len(requests) == 2
    assert requests[1].headers["If-None-Match"] == '"v1"'


async def test_max_age_shortens_freshness_and_is_bounded_by_cache_ttl(
    httpx_mock, make_client, clock
):
    httpx_mock.add_response(
        url=f"{BASE_URL}/short",
        json={"n": 1},
        headers={"Cache-Control": "max-age=30"},
    )
    httpx_mock.add_response(url=f"{BASE_URL}/short", json={"n": 2})
    httpx_mock.add_response(
        url=f"{BASE_URL}/long",
        json={"n": 1},
        headers={"Cache-Control": "max-age=3600"},
    )
    httpx_mock.add_response(url=f"{BASE_URL}/long", json={"n": 2})
    client = make_client(settings=FakeSettings(cache_enabled=True, cache_ttl=600))
    try:
        await client.request("GET", "short")
        clock.advance(29)
        assert (await client.request("GET", "short")).json() == {"n": 1}
        clock.advance(2)
        assert (await client.request("GET", "short")).json() == {"n": 2}

        await client.request("GET", "long")
        clock.advance(601)
        assert (await client.request("GET", "long")).json() == {"n": 2}
    finally:
        await client.aclose()


async def test_expires_header_and_heuristic_freshness(httpx_mock, make_client, clock):
    base_dt = datetime(2026, 1, 1, 12, 0, 0, tzinfo=UTC)
    expires_dt = base_dt + timedelta(seconds=120)
    last_mod_dt = base_dt - timedelta(seconds=1000)

    httpx_mock.add_response(
        url=f"{BASE_URL}/expires",
        json={"v": 1},
        headers={
            "Date": format_datetime(base_dt, usegmt=True),
            "Expires": format_datetime(expires_dt, usegmt=True),
        },
    )
    httpx_mock.add_response(url=f"{BASE_URL}/expires", json={"v": 2})
    httpx_mock.add_response(
        url=f"{BASE_URL}/heuristic",
        json={"v": 1},
        headers={
            "Date": format_datetime(base_dt, usegmt=True),
            "Last-Modified": format_datetime(last_mod_dt, usegmt=True),
        },
    )
    httpx_mock.add_response(url=f"{BASE_URL}/heuristic", json={"v": 2})

    client = make_client(settings=FakeSettings(cache_enabled=True, cache_ttl=600))
    try:
        await client.request("GET", "expires")
        clock.advance(119)
        assert (await client.request("GET", "expires")).json() == {"v": 1}
        clock.advance(2)
        assert (await client.request("GET", "expires")).json() == {"v": 2}

        await client.request("GET", "heuristic")
        clock.advance(99)  # 0.1 * 1000s = 100s
        assert (await client.request("GET", "heuristic")).json() == {"v": 1}
        clock.advance(2)
        assert (await client.request("GET", "heuristic")).json() == {"v": 2}
    finally:
        await client.aclose()


def test_compute_expires_at_edge_cases():
    now = 1_000_000.0
    assert (
        compute_expires_at(stored_at=now, default_ttl=600, cache_control="max-age=-5")
        == now + 600
    )
    assert (
        compute_expires_at(stored_at=now, default_ttl=600, cache_control="max-age=abc")
        == now + 600
    )
    assert compute_expires_at(stored_at=now, default_ttl=600, expires="0") == now
    assert is_no_cache('no-cache="Set-Cookie"') is True
    assert is_no_cache("max-age=60") is False
    assert extract_vary(
        ["Accept-Language, Accept-Encoding"], {"Accept-Language": "en"}
    ) == (("accept-language", "en"),)
    assert vary_matches((("accept-language", "en"),), {"accept-language": "en"}) is True
    assert (
        vary_matches((("accept-language", "en"),), {"accept-language": "de"}) is False
    )


def test_sqlite_cache_migrates_legacy_9_column_table(tmp_path):
    path = tmp_path / "legacy.sqlite3"
    conn = sqlite3.connect(path)
    conn.execute(
        """
        CREATE TABLE responses (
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
    )
    key = cache_key("GET", f"{BASE_URL}/legacy")
    conn.execute(
        "INSERT INTO responses"
        " (key, url, status, headers, body, etag, last_modified, stored_at, expires_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            key,
            f"{BASE_URL}/legacy",
            200,
            "[]",
            zlib.compress(b'{"legacy":true}'),
            '"v0"',
            None,
            100.0,
            700.0,
        ),
    )
    conn.commit()
    conn.close()

    cache = SqliteCache(path)
    try:
        legacy = cache.get(key)
        assert legacy is not None
        assert legacy.body == b'{"legacy":true}'
        assert legacy.vary == ()

        varied_key = cache_key("GET", f"{BASE_URL}/varied")
        cache.put(
            varied_key,
            CacheEntry(
                url=f"{BASE_URL}/varied",
                status=200,
                headers=(),
                body=b"{}",
                etag=None,
                last_modified=None,
                stored_at=100.0,
                expires_at=700.0,
                vary=(("accept-language", "en"),),
            ),
        )
        loaded = cache.get(varied_key)
        assert loaded is not None
        assert loaded.vary == (("accept-language", "en"),)
    finally:
        cache.close()


def test_sqlite_cache_put_compresses_and_serializes_outside_lock(tmp_path, monkeypatch):
    path = tmp_path / "lock_scope.sqlite3"
    cache = SqliteCache(path)
    lock_states: list[tuple[str, bool]] = []
    real_compress = zlib.compress
    real_dumps = json.dumps

    def spy_compress(data: bytes, *args, **kwargs) -> bytes:
        lock_states.append(("compress", cache._lock.locked()))
        return real_compress(data, *args, **kwargs)

    def spy_dumps(obj, *args, **kwargs) -> str:
        lock_states.append(("dumps", cache._lock.locked()))
        return real_dumps(obj, *args, **kwargs)

    monkeypatch.setattr("bibliofabric.cache.zlib.compress", spy_compress)
    monkeypatch.setattr("bibliofabric.cache.json.dumps", spy_dumps)

    key = cache_key("GET", f"{BASE_URL}/works")
    entry = CacheEntry(
        url=f"{BASE_URL}/works",
        status=200,
        headers=(("Content-Type", "application/json"),),
        body=b'{"ok":true}' * 200,
        etag='"v1"',
        last_modified=None,
        stored_at=100.0,
        expires_at=700.0,
        vary=(("accept-language", "en"),),
    )
    try:
        cache.put(key, entry)
        loaded = cache.get(key)
    finally:
        cache.close()

    assert ("compress", False) in lock_states
    assert lock_states.count(("dumps", False)) == 2
    assert all(locked is False for _, locked in lock_states)
    assert loaded == entry


def test_closed_sqlite_cache_drops_writes(tmp_path):
    path = tmp_path / "closed.sqlite3"
    cache = SqliteCache(path)
    entry = CacheEntry(
        url=f"{BASE_URL}/works",
        status=200,
        headers=(),
        body=b"{}",
        etag=None,
        last_modified=None,
        stored_at=100.0,
        expires_at=700.0,
    )
    cache.close()

    cache.put("key", entry)
    cache.evict("key")
