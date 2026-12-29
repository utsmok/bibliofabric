"""The budget gate: ``x-ratelimit-*`` headers, the hold until the reset, and the 429 veto.

CORE reports its budget in three headers. The reset is an ISO datetime
(``2026-12-28T23:28:31+0000``), not a number, which the core quota hook
cannot read, so the client feeds the limiter itself.
"""

from datetime import UTC, datetime, timedelta

import pytest

from bibliofabric import QuotaExhaustedError, RateLimitError
from bibliofabric._async import _concurrency
from bibliofabric.core import CoreClient

from ..conftest import load_fixture

SEARCH = load_fixture("works_search.json")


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


def retry_after(seconds: int) -> str:
    """A ``x-ratelimit-retry-after`` value ``seconds`` from now."""
    reset = datetime.now(UTC) + timedelta(seconds=seconds)
    return reset.strftime("%Y-%m-%dT%H:%M:%S+0000")


def budget_headers(remaining: int, reset: str | None = None) -> dict[str, str]:
    headers = {"x-ratelimit-limit": "10", "x-ratelimit-remaining": str(remaining)}
    if reset is not None:
        headers["x-ratelimit-retry-after"] = reset
    return headers


async def test_budget_headers_are_captured(client, httpx_mock):
    assert client.last_rate_limit_headers == {}
    httpx_mock.add_response(
        json=SEARCH, headers=budget_headers(9, "2026-12-28T23:18:16+0000")
    )
    await client.works.search(query="attention")
    assert client.last_rate_limit_headers == {
        "x-ratelimit-limit": "10",
        "x-ratelimit-remaining": "9",
        "x-ratelimit-retry-after": "2026-12-28T23:18:16+0000",
    }


async def test_spent_budget_holds_the_next_request_until_the_reset(
    httpx_mock, monkeypatch, settings
):
    _, sleeps = fake_clock(monkeypatch)
    httpx_mock.add_response(json=SEARCH, headers=budget_headers(0, retry_after(300)))
    httpx_mock.add_response(json=SEARCH)
    async with CoreClient(settings=settings) as client:
        await client.works.search(query="attention")
        await client.works.search(query="attention")
    # The wait counts from the response, so allow for the time the test took.
    assert sleeps == [pytest.approx(300.0, abs=5.0)]
    assert len(httpx_mock.get_requests()) == 2


async def test_reset_beyond_the_wait_bound_raises(httpx_mock, monkeypatch, settings):
    _, sleeps = fake_clock(monkeypatch)
    httpx_mock.add_response(json=SEARCH, headers=budget_headers(0, retry_after(7200)))
    waiting = settings.model_copy(update={"max_quota_wait": 3600.0})
    async with CoreClient(settings=waiting) as client:
        await client.works.search(query="attention")
        with pytest.raises(QuotaExhaustedError, match="max_quota_wait"):
            await client.works.search(query="attention")
    assert sleeps == []
    assert len(httpx_mock.get_requests()) == 1


async def test_raise_policy_refuses_to_wait(httpx_mock, monkeypatch, settings):
    _, sleeps = fake_clock(monkeypatch)
    httpx_mock.add_response(json=SEARCH, headers=budget_headers(0, retry_after(300)))
    raising = settings.model_copy(update={"quota_exceeded": "raise"})
    async with CoreClient(settings=raising) as client:
        await client.works.search(query="attention")
        with pytest.raises(QuotaExhaustedError, match="'raise'"):
            await client.works.search(query="attention")
    assert sleeps == []
    assert len(httpx_mock.get_requests()) == 1


@pytest.mark.parametrize("reset", [None, "soon", ""])
async def test_spent_budget_without_a_usable_reset_refuses_to_guess(
    reset, httpx_mock, monkeypatch, settings
):
    fake_clock(monkeypatch)
    httpx_mock.add_response(json=SEARCH, headers=budget_headers(0, reset))
    async with CoreClient(settings=settings) as client:
        await client.works.search(query="attention")
        with pytest.raises(QuotaExhaustedError, match="reset time"):
            await client.works.search(query="attention")
    assert len(httpx_mock.get_requests()) == 1


async def test_a_naive_reset_is_read_as_utc(httpx_mock, monkeypatch, settings):
    _, sleeps = fake_clock(monkeypatch)
    reset = (datetime.now(UTC) + timedelta(seconds=120)).strftime("%Y-%m-%dT%H:%M:%S")
    httpx_mock.add_response(json=SEARCH, headers=budget_headers(0, reset))
    httpx_mock.add_response(json=SEARCH)
    async with CoreClient(settings=settings) as client:
        await client.works.search(query="attention")
        await client.works.search(query="attention")
    assert sleeps == [pytest.approx(120.0, abs=5.0)]


async def test_a_refilled_budget_clears_the_hold(httpx_mock, monkeypatch, settings):
    _, sleeps = fake_clock(monkeypatch)
    # No pacing, so the fake clock records the quota sleep and nothing else.
    unpaced = settings.model_copy(update={"max_requests_per_second": None})
    httpx_mock.add_response(json=SEARCH, headers=budget_headers(0, retry_after(60)))
    httpx_mock.add_response(json=SEARCH, headers=budget_headers(5))
    httpx_mock.add_response(json=SEARCH)
    async with CoreClient(settings=unpaced) as client:
        await client.works.search(query="attention")
        await client.works.search(query="attention")
        # The second response reported budget left, so the third request goes out at once.
        await client.works.search(query="attention")
    assert sleeps == [pytest.approx(60.0, abs=5.0)]
    assert len(httpx_mock.get_requests()) == 3


async def test_429_is_sent_once_and_raises(httpx_mock, monkeypatch, settings):
    _, sleeps = fake_clock(monkeypatch)
    retrying = settings.model_copy(update={"max_retries": 3, "max_retry_wait": 0.0})
    # A keyless 429 answers with an empty HTML body. Every refused request
    # counted, so the client must not retry it. The reset lies beyond
    # max_quota_wait, so the next call raises instead of waiting for it.
    httpx_mock.add_response(
        status_code=429,
        text="",
        headers={
            **budget_headers(0, retry_after(7200)),
            "content-type": "text/html; charset=UTF-8",
        },
    )
    async with CoreClient(settings=retrying) as client:
        with pytest.raises(RateLimitError):
            await client.works.search(query="attention")
        assert client.last_rate_limit_headers["x-ratelimit-remaining"] == "0"
        with pytest.raises(QuotaExhaustedError, match="max_quota_wait"):
            await client.works.search(query="attention")
    assert sleeps == []
    assert len(httpx_mock.get_requests()) == 1


async def test_other_errors_keep_the_default_retry_policy(httpx_mock, settings):
    retrying = settings.model_copy(update={"max_retries": 1, "max_retry_wait": 0.0})
    httpx_mock.add_response(status_code=503, json={}, headers={"Retry-After": "0"})
    httpx_mock.add_response(json=SEARCH)
    async with CoreClient(settings=retrying) as client:
        page = await client.works.search(query="attention")
    assert page.total == 2
    assert len(httpx_mock.get_requests()) == 2
