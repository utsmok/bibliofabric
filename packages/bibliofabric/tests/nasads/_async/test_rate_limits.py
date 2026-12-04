"""Per-endpoint rate classes, daily window caps, and the quota header gate."""

import httpx
import pytest

from bibliofabric import QuotaExhaustedError
from bibliofabric._async import _concurrency
from bibliofabric.nasads import NasAdsClient, NasAdsSettings

from ..conftest import BASE_URL, doc, search_envelope


def fake_clock(monkeypatch):
    """Patch the limiter clock and sleep; sleeps advance the fake clock."""
    clock = [1000.0]
    sleeps: list[float] = []
    monkeypatch.setattr(_concurrency, "_now", lambda: clock[0])

    async def fake_sleep(seconds: float) -> None:
        sleeps.append(seconds)
        clock[0] += seconds

    monkeypatch.setattr(_concurrency, "sleep", fake_sleep)
    return clock, sleeps


def test_rate_class_routing(client):
    assert (
        client._rate_class(httpx.Request("GET", f"{BASE_URL}/v1/search/query"))
        == "search"
    )
    assert (
        client._rate_class(httpx.Request("POST", f"{BASE_URL}/v1/search/bigquery"))
        == "bigquery"
    )
    assert (
        client._rate_class(httpx.Request("GET", f"{BASE_URL}/v1/search/tokens"))
        == "default"
    )
    assert (
        client._rate_class(httpx.Request("GET", f"{BASE_URL}/v1/export/bibtex"))
        == "default"
    )


def test_default_window_caps_follow_the_documented_quotas():
    settings = NasAdsSettings(_env_file=None, api_token="test-token")
    assert settings.window_limits == {
        "search": (5000, 86400.0),
        "bigquery": (100, 86400.0),
    }


def test_window_caps_overridable_by_environment(monkeypatch):
    monkeypatch.setenv(
        "NASADS_WINDOW_LIMITS", '{"search": [10, 60.0], "bigquery": [3, 60.0]}'
    )
    settings = NasAdsSettings(_env_file=None, api_token="test-token")
    assert settings.window_limits == {"search": (10, 60.0), "bigquery": (3, 60.0)}


async def test_daily_cap_blocks_the_next_search(httpx_mock, monkeypatch):
    _, sleeps = fake_clock(monkeypatch)
    settings = NasAdsSettings(
        _env_file=None,
        api_token="test-token",
        connect_timeout=None,
        follow_redirects=False,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
        user_agent=None,
        mailto=None,
        window_limits={"search": (1, 3600.0)},
    )
    httpx_mock.add_response(json=search_envelope([doc("2020astro.field")]))
    httpx_mock.add_response(json=search_envelope([doc("2021astro.field")]))
    async with NasAdsClient(settings=settings) as client:
        await client.records.search(query="exoplanets")
        # The search class is capped at one request per window; the second
        # search waits out the roll.
        await client.records.search(query="exoplanets")
    assert sleeps == [pytest.approx(3600.0)]
    assert len(httpx_mock.get_requests()) == 2


async def test_quota_headers_gate_until_the_reset(httpx_mock, monkeypatch):
    _, sleeps = fake_clock(monkeypatch)
    settings = NasAdsSettings(
        _env_file=None,
        api_token="test-token",
        connect_timeout=None,
        follow_redirects=False,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
        user_agent=None,
        mailto=None,
    )
    exhausted = {
        "X-RateLimit-Limit": "5000",
        "X-RateLimit-Remaining": "0",
        "X-RateLimit-Reset": "1000030",
    }
    httpx_mock.add_response(headers=exhausted, json=search_envelope([]))
    httpx_mock.add_response(json=search_envelope([doc("2020astro.field")]))
    async with NasAdsClient(settings=settings) as client:
        monkeypatch.setattr(client, "_now_epoch", lambda: 1000000.0)
        await client.records.search(query="exoplanets")
        # The search answer reports no remaining quota and a reset 30 seconds
        # ahead; the next search waits it out instead of spending a 429.
        await client.records.search(query="exoplanets")
    assert sleeps == [pytest.approx(30.0)]


async def test_quota_raise_policy_stops_the_client(httpx_mock, monkeypatch):
    _, sleeps = fake_clock(monkeypatch)
    settings = NasAdsSettings(
        _env_file=None,
        api_token="test-token",
        connect_timeout=None,
        follow_redirects=False,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
        user_agent=None,
        mailto=None,
        quota_exceeded="raise",
    )
    exhausted = {
        "X-RateLimit-Limit": "100",
        "X-RateLimit-Remaining": "0",
        "X-RateLimit-Reset": "1000030",
    }
    httpx_mock.add_response(headers=exhausted, json=search_envelope([]))
    async with NasAdsClient(settings=settings) as client:
        monkeypatch.setattr(client, "_now_epoch", lambda: 1000000.0)
        await client.records.search(query="exoplanets")
        with pytest.raises(QuotaExhaustedError, match="'raise'"):
            await client.records.search(query="exoplanets")
    assert sleeps == []
    assert len(httpx_mock.get_requests()) == 1
