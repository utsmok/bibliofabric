"""The OpenAlex quota header gate: remaining credits, reset in seconds."""

from typing import Any

import pytest

from bibliofabric import QuotaExhaustedError
from bibliofabric._async import _concurrency
from bibliofabric.openalex import OpenAlexClient, OpenAlexSettings

from ..conftest import entity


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


def make_settings(**overrides: Any) -> OpenAlexSettings:
    fields: dict[str, Any] = {
        "_env_file": None,
        "api_key": "test-key",
        "auth_scheme": "query",
        "connect_timeout": None,
        "follow_redirects": False,
        "max_requests_per_second": 1_000_000.0,
        "max_concurrency": 5,
        "max_retries": 0,
        "max_retry_wait": 0.05,
        "timeout": 5.0,
        "user_agent": None,
        "mailto": None,
    }
    fields.update(overrides)
    return OpenAlexSettings(**fields)


async def test_exhausted_credits_gate_until_the_reset(httpx_mock, monkeypatch):
    _, sleeps = fake_clock(monkeypatch)
    httpx_mock.add_response(
        json=entity("W1"),
        headers={
            "x-ratelimit-limit": "10000",
            "x-ratelimit-remaining": "0",
            "x-ratelimit-reset": "3000",
        },
    )
    httpx_mock.add_response(json=entity("W2"))
    async with OpenAlexClient(settings=make_settings()) as client:
        await client.works.get("W1")
        # No credits left and the reset is 3,000 seconds away, below the
        # default wait bound, so the next request sleeps it out.
        await client.works.get("W2")
    assert sleeps == [pytest.approx(3000.0)]
    assert len(httpx_mock.get_requests()) == 2


async def test_exhausted_credits_raise_under_the_raise_policy(httpx_mock, monkeypatch):
    _, sleeps = fake_clock(monkeypatch)
    httpx_mock.add_response(
        json=entity("W1"),
        headers={
            "x-ratelimit-remaining": "0",
            "x-ratelimit-reset": "30422",
        },
    )
    async with OpenAlexClient(settings=make_settings(quota_exceeded="raise")) as client:
        await client.works.get("W1")
        with pytest.raises(QuotaExhaustedError, match="'raise'"):
            await client.works.get("W2")
    assert sleeps == []
    assert len(httpx_mock.get_requests()) == 1


async def test_reset_beyond_the_wait_bound_raises(httpx_mock, monkeypatch):
    _, sleeps = fake_clock(monkeypatch)
    httpx_mock.add_response(
        json=entity("W1"),
        headers={
            "x-ratelimit-remaining": "0",
            "x-ratelimit-reset": "90000",
        },
    )
    async with OpenAlexClient(settings=make_settings(max_quota_wait=3600.0)) as client:
        await client.works.get("W1")
        with pytest.raises(QuotaExhaustedError, match="max_quota_wait"):
            await client.works.get("W2")
    assert sleeps == []
    assert len(httpx_mock.get_requests()) == 1


async def test_missing_reset_header_refuses_to_guess(httpx_mock, monkeypatch):
    fake_clock(monkeypatch)
    httpx_mock.add_response(
        json=entity("W1"),
        headers={"x-ratelimit-remaining": "0"},
    )
    async with OpenAlexClient(settings=make_settings()) as client:
        await client.works.get("W1")
        with pytest.raises(QuotaExhaustedError, match="reset time"):
            await client.works.get("W2")


def test_no_request_window_cap_is_declared():
    settings = OpenAlexSettings(_env_file=None, api_key=None)
    assert settings.window_limits == {}
    assert settings.max_requests_per_window is None
    assert settings.window_seconds is None
