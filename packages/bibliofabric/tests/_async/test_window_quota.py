"""Window caps, quota holds, and the client quota header hook."""

from typing import Any, ClassVar

import httpx
import pytest
from pydantic import ValidationError as PydanticValidationError

from bibliofabric import BaseApiClient, QuotaExhaustedError
from bibliofabric._async import _concurrency
from bibliofabric.config import BaseApiSettings

from .conftest import BASE_URL, FakeSettings, FakeUnwrapper

# The limiter clocks are patched, so no test here sleeps for real.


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


async def test_window_cap_blocks_until_window_rolls(monkeypatch):
    _, sleeps = fake_clock(monkeypatch)
    limiter = _concurrency.Limiter(
        {"default": None}, max_concurrency=5, window_limits={"default": (2, 10.0)}
    )
    await limiter.acquire()
    limiter.release()
    await limiter.acquire()
    limiter.release()
    assert sleeps == []

    # The third request waits for the window to roll over; after the roll the
    # counter restarts at one, so the fourth request is admitted immediately.
    await limiter.acquire()
    limiter.release()
    assert sleeps == [pytest.approx(10.0)]
    await limiter.acquire()
    limiter.release()
    assert sleeps == [pytest.approx(10.0)]


async def test_window_and_pacing_wait_in_the_same_acquire(monkeypatch):
    _, sleeps = fake_clock(monkeypatch)
    limiter = _concurrency.Limiter(
        {"default": 1.0}, max_concurrency=5, window_limits={"default": (2, 10.0)}
    )
    await limiter.acquire()
    limiter.release()
    await limiter.acquire()
    limiter.release()
    assert sleeps == [pytest.approx(1.0)]

    # The window started at t=1000 and is full; the third request first waits
    # out the window (t=1010, which rolls it), then books its pacing slot
    # without an extra wait.
    await limiter.acquire()
    limiter.release()
    assert sleeps == [pytest.approx(1.0), pytest.approx(9.0)]


async def test_window_scoped_to_its_class(monkeypatch):
    clock, sleeps = fake_clock(monkeypatch)
    limiter = _concurrency.Limiter(
        {}, max_concurrency=5, window_limits={"a": (1, 10.0)}
    )
    await limiter.acquire("a")
    limiter.release()
    await limiter.acquire("a")
    limiter.release()
    assert sleeps == [pytest.approx(10.0)]

    # An undeclared class falls back to "default", which has no window here.
    await limiter.acquire("b")
    limiter.release()
    assert sleeps == [pytest.approx(10.0)]
    clock[0] += 11.0
    await limiter.acquire("a")
    limiter.release()
    assert sleeps == [pytest.approx(10.0)]


async def test_quota_hold_waits_until_reset(monkeypatch):
    _, sleeps = fake_clock(monkeypatch)
    limiter = _concurrency.Limiter({}, max_concurrency=5)
    limiter.update_quota("default", remaining=0, reset_in=30.0)
    await limiter.acquire()
    limiter.release()
    assert sleeps == [pytest.approx(30.0)]

    # The hold cleared after the reset passed; the next send does not wait.
    await limiter.acquire()
    limiter.release()
    assert sleeps == [pytest.approx(30.0)]

    # A positive remaining clears the hold outright.
    limiter.update_quota("default", remaining=5, reset_in=None)
    await limiter.acquire()
    limiter.release()
    assert sleeps == [pytest.approx(30.0)]


async def test_quota_hold_keeps_waiting_until_the_reset_passes(monkeypatch):
    clock, sleeps = fake_clock(monkeypatch)
    limiter = _concurrency.Limiter({}, max_concurrency=5)
    limiter.update_quota("default", remaining=0, reset_in=60.0)
    clock[0] += 30.0  # half the wait elapsed while the caller did other work
    await limiter.acquire()
    limiter.release()
    assert sleeps == [pytest.approx(30.0)]


async def test_quota_raise_policy_refuses_to_wait(monkeypatch):
    _, sleeps = fake_clock(monkeypatch)
    limiter = _concurrency.Limiter({}, max_concurrency=5, quota_policy="raise")
    limiter.update_quota("default", remaining=0, reset_in=30.0)
    with pytest.raises(QuotaExhaustedError, match="'raise'"):
        await limiter.acquire()
    assert sleeps == []


async def test_quota_wait_beyond_the_bound_raises(monkeypatch):
    _, sleeps = fake_clock(monkeypatch)
    limiter = _concurrency.Limiter({}, max_concurrency=5, max_quota_wait=60.0)
    limiter.update_quota("default", remaining=0, reset_in=3600.0)
    with pytest.raises(QuotaExhaustedError, match="max_quota_wait"):
        await limiter.acquire()
    assert sleeps == []


async def test_quota_without_a_reset_time_raises(monkeypatch):
    _, sleeps = fake_clock(monkeypatch)
    limiter = _concurrency.Limiter({}, max_concurrency=5)
    limiter.update_quota("default", remaining=0, reset_in=None)
    with pytest.raises(QuotaExhaustedError, match="reset time"):
        await limiter.acquire()
    assert sleeps == []


def test_limiter_rejects_bad_arguments():
    with pytest.raises(ValueError, match="cap"):
        _concurrency.Limiter({}, 1, {"a": (0, 10.0)})
    with pytest.raises(ValueError, match="window"):
        _concurrency.Limiter({}, 1, {"a": (1, 0.0)})
    bad_policy: dict[str, Any] = {"quota_policy": "ignore"}
    with pytest.raises(ValueError, match="quota_policy"):
        _concurrency.Limiter({}, 1, **bad_policy)
    with pytest.raises(ValueError, match="max_quota_wait"):
        _concurrency.Limiter({}, 1, max_quota_wait=-1.0)


def test_settings_validate_window_fields():
    with pytest.raises(PydanticValidationError, match="window"):
        FakeSettings(max_requests_per_window=10)
    with pytest.raises(PydanticValidationError, match="window_seconds"):
        FakeSettings(window_seconds=10.0)
    with pytest.raises(PydanticValidationError, match="cap"):
        FakeSettings(window_limits={"a": (0, 10.0)})
    with pytest.raises(PydanticValidationError, match="window"):
        FakeSettings(window_limits={"a": (1, -1.0)})
    ok = FakeSettings(max_requests_per_window=100, window_seconds=60.0)
    assert ok.max_requests_per_window == 100
    assert ok.window_seconds == 60.0


class QuotaClient(BaseApiClient):
    """Fake client that watches the standard quota header trio."""

    quota_headers: ClassVar[tuple[str, str, str] | None] = (
        "X-RateLimit-Limit",
        "X-RateLimit-Remaining",
        "X-RateLimit-Reset",
    )


def make_quota_client(httpx_mock, **settings_kwargs) -> QuotaClient:
    settings = FakeSettings(**settings_kwargs)
    http = httpx.AsyncClient(base_url=BASE_URL)
    return QuotaClient(
        base_url=BASE_URL,
        settings=settings,
        unwrapper=FakeUnwrapper(),
        http_client=http,
    )


EXHAUSTED_HEADERS = {
    "X-RateLimit-Limit": "100",
    "X-RateLimit-Remaining": "0",
    "X-RateLimit-Reset": "1000030",
}


async def test_client_waits_for_the_quota_reset(httpx_mock, monkeypatch):
    _, sleeps = fake_clock(monkeypatch)
    httpx_mock.add_response(headers=EXHAUSTED_HEADERS, json={})
    httpx_mock.add_response(json={})
    client = make_quota_client(httpx_mock)
    monkeypatch.setattr(client, "_now_epoch", lambda: 1000000.0)

    first = await client.request("GET", "a")
    assert first.status_code == 200
    # The exhausted headers latch a hold of 30 seconds (epoch 1000030 minus
    # the faked wall clock of 1000000); the next send waits it out.
    second = await client.request("GET", "b")
    assert second.status_code == 200
    assert sleeps == [pytest.approx(30.0)]


async def test_client_quota_raise_policy(httpx_mock, monkeypatch):
    _, sleeps = fake_clock(monkeypatch)
    httpx_mock.add_response(headers=EXHAUSTED_HEADERS, json={})
    client = make_quota_client(httpx_mock, quota_exceeded="raise")
    monkeypatch.setattr(client, "_now_epoch", lambda: 1000000.0)
    await client.request("GET", "a")
    with pytest.raises(QuotaExhaustedError, match="'raise'"):
        await client.request("GET", "b")
    assert sleeps == []
    assert len(httpx_mock.get_requests()) == 1


async def test_client_quota_wait_beyond_the_bound(httpx_mock, monkeypatch):
    _, sleeps = fake_clock(monkeypatch)
    httpx_mock.add_response(headers=EXHAUSTED_HEADERS, json={})
    client = make_quota_client(httpx_mock, max_quota_wait=5.0)
    monkeypatch.setattr(client, "_now_epoch", lambda: 1000000.0)
    await client.request("GET", "a")
    with pytest.raises(QuotaExhaustedError, match="max_quota_wait"):
        await client.request("GET", "b")
    assert sleeps == []


async def test_client_positive_remaining_and_bad_headers_leave_no_hold(
    httpx_mock, monkeypatch
):
    _, sleeps = fake_clock(monkeypatch)
    httpx_mock.add_response(headers=EXHAUSTED_HEADERS, json={})
    httpx_mock.add_response(
        headers={"X-RateLimit-Remaining": "50", "X-RateLimit-Reset": "junk"}, json={}
    )
    httpx_mock.add_response(json={})
    client = make_quota_client(httpx_mock)
    monkeypatch.setattr(client, "_now_epoch", lambda: 1000000.0)

    await client.request("GET", "a")
    # The exhausted first answer costs one wait for the second send. The
    # second answer reports quota left again (with an unparseable reset,
    # which is ignored), so the hold is gone and the third send is immediate.
    await client.request("GET", "b")
    await client.request("GET", "c")
    assert sleeps == [pytest.approx(30.0)]
    assert len(httpx_mock.get_requests()) == 3


async def test_client_ignores_quota_headers_without_the_hook(
    httpx_mock, monkeypatch, make_client
):
    _, sleeps = fake_clock(monkeypatch)
    httpx_mock.add_response(headers=EXHAUSTED_HEADERS, json={})
    httpx_mock.add_response(json={})
    client = make_client(settings=FakeSettings())
    monkeypatch.setattr(client, "_now_epoch", lambda: 1000000.0)
    await client.request("GET", "a")
    await client.request("GET", "b")
    assert sleeps == []


def test_base_settings_default_quota_policy_is_wait():
    settings = BaseApiSettings(_env_file=None)
    assert settings.quota_exceeded == "wait"
    assert settings.max_quota_wait == 3600.0
    assert settings.window_limits == {}
    assert settings.max_requests_per_window is None
    assert settings.window_seconds is None
