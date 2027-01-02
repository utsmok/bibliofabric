"""Consumer-visible behavior of BaseApiClient: error mapping, retries, JSON."""

import base64
import logging
import time
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime
from typing import Any, cast
from urllib.parse import parse_qs

import httpx
import pytest
import tenacity

from bibliofabric import (
    APIError,
    AuthError,
    BaseApiClient,
    BasicAuth,
    BlockedError,
    ConfigurationError,
    NetworkError,
    NotFoundError,
    RateLimitError,
    RefreshTokenAuth,
    TimeoutError,
    ValidationError,
    disable_retries,
    validate_model,
)
from bibliofabric._async import _concurrency
from bibliofabric._async.client import _RetryAfterWait
from bibliofabric.auth import (
    ClientCredentialsAuth,
    HeaderAuth,
    NoAuth,
    QueryParameterAuth,
    StaticTokenAuth,
)

from .conftest import BASE_URL, FakeSettings, FakeUnwrapper, Widget, Widgets


class _Veto429Client(BaseApiClient):
    def _is_retryable(self, response: httpx.Response) -> bool:
        return response.status_code != 429 and super()._is_retryable(response)


async def test_error_status_mapping(httpx_mock, make_client):
    cases = [
        ("/s404", 404, NotFoundError),
        ("/s429", 429, RateLimitError),
        ("/s401", 401, AuthError),
        ("/s403", 403, AuthError),
        ("/s500", 500, APIError),
    ]
    for path, status, _ in cases:
        httpx_mock.add_response(url=f"{BASE_URL}{path}", status_code=status, json={})
    client = make_client(settings=FakeSettings(max_retries=0))
    for path, status, exception in cases:
        with pytest.raises(exception) as excinfo:
            await client.request("GET", path.lstrip("/"))
        assert excinfo.value.status_code == status
        assert excinfo.value.request is not None
        assert excinfo.value.response is not None


async def test_error_body_exposed_and_formatted_on_vetoed_429(httpx_mock):
    httpx_mock.add_response(
        url=f"{BASE_URL}/budget",
        status_code=429,
        headers={"Retry-After": "12"},
        json={"reason": "daily_budget", "message": "Daily budget exhausted"},
    )
    client = _Veto429Client(
        base_url=BASE_URL,
        settings=FakeSettings(max_retries=3),
        unwrapper=FakeUnwrapper(),
    )
    try:
        with pytest.raises(RateLimitError) as excinfo:
            await client.request("GET", "budget")
    finally:
        await client.aclose()
    assert excinfo.value.body == {
        "reason": "daily_budget",
        "message": "Daily budget exhausted",
    }
    assert excinfo.value.retry_after == 12.0
    assert "reason=daily_budget" in str(excinfo.value)
    assert "Daily budget exhausted" in str(excinfo.value)


async def test_auth_error_exposes_json_body(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/secret",
        status_code=401,
        json={"error": "invalid_api_key", "message": "API key rejected"},
    )
    client = make_client(settings=FakeSettings(max_retries=0))
    with pytest.raises(AuthError) as excinfo:
        await client.request("GET", "secret")
    assert excinfo.value.body == {
        "error": "invalid_api_key",
        "message": "API key rejected",
    }
    assert "invalid_api_key" in str(excinfo.value)


async def test_error_body_none_for_plain_text(httpx_mock, make_client):
    httpx_mock.add_response(url=f"{BASE_URL}/text", status_code=500, text="oops")
    client = make_client(settings=FakeSettings(max_retries=0))
    with pytest.raises(APIError) as excinfo:
        await client.request("GET", "text")
    assert excinfo.value.body is None
    assert "oops" in str(excinfo.value)


async def test_error_str_handles_response_without_request():
    response = httpx.Response(404, text="not here")
    error = APIError("Missing item", response=response)
    assert error.request is None
    assert error.status_code == 404
    rendered = str(error)
    assert "status: 404" in rendered
    assert "not here" in rendered


async def test_get_returns_model(httpx_mock, make_client):
    httpx_mock.add_response(url=f"{BASE_URL}/works/w1", json={"id": "w1", "title": "T"})
    client = make_client()
    works = Widgets(client)
    widget = await works.get("w1")
    assert isinstance(widget, Widget)
    assert widget.title == "T"


async def test_retry_after_header_honored(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works",
        status_code=429,
        headers={"Retry-After": "0.1"},
        json={},
    )
    httpx_mock.add_response(url=f"{BASE_URL}/works", json={"results": [], "total": 0})
    client = make_client(settings=FakeSettings(max_retries=2))
    started = time.monotonic()
    response = await client.request("GET", "works")
    assert response.status_code == 200
    assert time.monotonic() - started >= 0.08


async def test_retry_after_exceeding_max_retry_wait_is_honored(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works",
        status_code=429,
        headers={"Retry-After": "0.3"},
        json={},
    )
    httpx_mock.add_response(url=f"{BASE_URL}/works", json={"results": [], "total": 0})
    client = make_client(settings=FakeSettings(max_retries=1, max_retry_wait=0.05))
    started = time.monotonic()
    response = await client.request("GET", "works")
    assert response.status_code == 200
    assert time.monotonic() - started >= 0.25


def _retry_wait_state(exception: BaseException) -> tenacity.RetryCallState:
    retrying = tenacity.Retrying(stop=tenacity.stop_after_attempt(1))
    state = tenacity.RetryCallState(retrying, None, (), {})
    state.set_exception((type(exception), exception, exception.__traceback__))
    return state


def test_retry_wait_honors_retry_after_seconds_uncapped():
    request = httpx.Request("GET", f"{BASE_URL}/works")
    response = httpx.Response(429, headers={"Retry-After": "300"}, request=request)
    error = RateLimitError("limited", response=response)
    wait = _RetryAfterWait(max_retry_wait=60.0)
    assert wait(_retry_wait_state(error)) == 300.0


def test_retry_wait_honors_http_date_uncapped():
    future = datetime.now(UTC) + timedelta(seconds=60)
    request = httpx.Request("GET", f"{BASE_URL}/dated")
    response = httpx.Response(
        503,
        headers={"Retry-After": format_datetime(future, usegmt=True)},
        request=request,
    )
    error = APIError("unavailable", response=response)
    wait = _RetryAfterWait(max_retry_wait=0.05)
    assert wait(_retry_wait_state(error)) > 55


def test_retry_wait_fallback_backoff_is_capped():
    wait = _RetryAfterWait(max_retry_wait=0.0)
    assert wait(_retry_wait_state(APIError("no header"))) == 0.0


async def test_429_without_retry_after_latches_its_backoff_before_the_retry(
    httpx_mock, make_client, monkeypatch
):
    httpx_mock.add_response(url=f"{BASE_URL}/works", status_code=429, json={})
    httpx_mock.add_response(url=f"{BASE_URL}/works", json={"results": [], "total": 0})
    client = make_client(settings=FakeSettings(max_retries=1, max_retry_wait=0.5))
    latched: list[tuple[int, float, float]] = []
    latch = client._latch_backoff

    def spy(retry_state: tenacity.RetryCallState, rate_class: str) -> None:
        latch(retry_state, rate_class)
        assert retry_state.next_action is not None
        latched.append(
            (
                len(httpx_mock.get_requests()),
                retry_state.next_action.sleep,
                client._limiter._cooldown_wait("default"),
            )
        )

    monkeypatch.setattr(client, "_latch_backoff", spy)
    response = await client.request("GET", "works")
    assert response.status_code == 200
    # The retry was not sent yet, and the class holds for the wait it is about to sleep.
    sent_before, sleep, hold = latched[0]
    assert sent_before == 1
    assert hold == pytest.approx(sleep, abs=0.01)


def test_backoff_latch_leaves_a_retry_after_and_other_statuses_alone(make_client):
    client = make_client()
    request = httpx.Request("GET", f"{BASE_URL}/works")
    for error in (
        RateLimitError(
            "limited",
            response=httpx.Response(
                429, headers={"Retry-After": "300"}, request=request
            ),
        ),
        APIError("down", response=httpx.Response(503, request=request)),
    ):
        state = _retry_wait_state(error)
        state.next_action = tenacity.RetryAction(1.0)
        client._latch_backoff(state, "default")
    assert client._limiter._cooldown_wait("default") == 0.0


async def test_retry_after_http_date_honored_uncapped(httpx_mock, make_client):
    future = datetime.now(UTC).replace(microsecond=0) + timedelta(seconds=2)
    httpx_mock.add_response(
        url=f"{BASE_URL}/dated",
        status_code=503,
        headers={"Retry-After": format_datetime(future, usegmt=True)},
        json={},
    )
    httpx_mock.add_response(url=f"{BASE_URL}/dated", json={"ok": True})
    client = make_client(settings=FakeSettings(max_retries=1, max_retry_wait=0.05))
    started = time.monotonic()
    response = await client.request("GET", "dated")
    assert response.status_code == 200
    assert time.monotonic() - started >= 0.8


async def test_retry_gives_up_after_max_retries(httpx_mock, make_client):
    for _ in range(3):
        httpx_mock.add_response(
            url=f"{BASE_URL}/works",
            status_code=503,
            headers={"Retry-After": "0"},
            json={},
        )
    client = make_client(settings=FakeSettings(max_retries=2))
    with pytest.raises(APIError) as excinfo:
        await client.request("GET", "works")
    assert excinfo.value.response is not None
    assert excinfo.value.response.status_code == 503
    assert len(httpx_mock.get_requests()) == 3


async def test_429_not_retried_when_vetoed(httpx_mock):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works", status_code=429, json={"reason": "daily_budget"}
    )

    client = _Veto429Client(
        base_url=BASE_URL,
        settings=FakeSettings(max_retries=3),
        unwrapper=FakeUnwrapper(),
    )
    try:
        with pytest.raises(RateLimitError) as excinfo:
            await client.request("GET", "works")
    finally:
        await client.aclose()
    assert excinfo.value.body == {"reason": "daily_budget"}
    assert len(httpx_mock.get_requests()) == 1


async def test_network_and_timeout_errors_and_redaction(httpx_mock, make_client):
    httpx_mock.add_exception(
        httpx.ConnectError("boom https://fake.test/api/down?api_key=supersecret"),
        url=f"{BASE_URL}/down?api_key=supersecret",
    )
    httpx_mock.add_exception(httpx.ReadTimeout("t"), url=f"{BASE_URL}/slow")
    client = make_client(settings=FakeSettings(max_retries=0))
    with pytest.raises(NetworkError) as net_exc:
        await client.request("GET", "down", params={"api_key": "supersecret"})
    assert "supersecret" not in net_exc.value.message
    assert "supersecret" not in str(net_exc.value)
    with pytest.raises(TimeoutError) as excinfo:
        await client.request("GET", "slow")
    assert isinstance(excinfo.value, TimeoutError)


async def test_get_json_and_invalid_json_raises_api_error(httpx_mock, make_client):
    httpx_mock.add_response(url=f"{BASE_URL}/works", json={"results": [1]})
    httpx_mock.add_response(url=f"{BASE_URL}/html", text="<html>maintenance</html>")
    client = make_client()
    assert await client.get_json("works", headers={"X-Custom": "1"}) == {"results": [1]}
    assert httpx_mock.get_requests()[0].headers["X-Custom"] == "1"
    with pytest.raises(APIError) as excinfo:
        await client.get_json("html")
    assert excinfo.value.status_code == 200
    assert "invalid JSON" in str(excinfo.value)


async def test_challenge_page_raises_blocked_error(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/wall",
        text="<!DOCTYPE html><html><head><title>Just a moment...</title>"
        "<script src='/cdn-cgi/challenge-platform/x'></script></head></html>",
    )
    with pytest.raises(BlockedError) as excinfo:
        await make_client().get_json("wall")
    assert isinstance(excinfo.value, APIError)
    assert not isinstance(excinfo.value, NotFoundError)
    assert "bot challenge" in str(excinfo.value)


async def test_empty_202_raises_blocked_error(httpx_mock, make_client):
    httpx_mock.add_response(url=f"{BASE_URL}/waf", status_code=202, content=b"")
    with pytest.raises(BlockedError, match="status 202"):
        await make_client().get_json("waf")


@pytest.mark.parametrize(
    ("header_name", "header_value"),
    [
        ("x-amzn-waf-action", "captcha"),
        ("X-Amzn-Waf-Action", "challenge"),
    ],
)
async def test_405_with_aws_waf_header_raises_blocked_error(
    httpx_mock, make_client, header_name, header_value
):
    httpx_mock.add_response(
        url=f"{BASE_URL}/waf?api_key=secret-token",
        status_code=405,
        headers={header_name: header_value, "content-type": "text/html"},
        text="<!DOCTYPE html><html><head><title>Human Verification</title></head></html>",
    )
    client = make_client(
        settings=FakeSettings(max_retries=0),
        auth=QueryParameterAuth("api_key", "secret-token"),
    )
    with pytest.raises(BlockedError) as excinfo:
        await client.request("GET", "waf")
    assert isinstance(excinfo.value, APIError)
    assert excinfo.value.status_code == 405
    assert excinfo.value.response is not None
    assert "secret-token" not in str(excinfo.value)


async def test_405_with_aws_waf_html_markers_raises_blocked_error(
    httpx_mock, make_client
):
    httpx_mock.add_response(
        url=f"{BASE_URL}/waf-html",
        status_code=405,
        headers={"content-type": "text/html; charset=UTF-8"},
        text=(
            "<!DOCTYPE html><html><head><title>Human Verification</title>"
            "<script>window.awsWafCookieDomainList=[];window.gokuProps={};</script>"
            "</head></html>"
        ),
    )
    with pytest.raises(BlockedError) as excinfo:
        await make_client(settings=FakeSettings(max_retries=0)).request(
            "GET", "waf-html"
        )
    assert excinfo.value.status_code == 405
    assert excinfo.value.response is not None


async def test_405_without_challenge_signals_raises_api_error(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/method-not-allowed",
        status_code=405,
        headers={"allow": "POST"},
        text="Method Not Allowed",
    )
    with pytest.raises(APIError) as excinfo:
        await make_client(settings=FakeSettings(max_retries=0)).request(
            "GET", "method-not-allowed"
        )
    assert not isinstance(excinfo.value, BlockedError)
    assert excinfo.value.status_code == 405


@pytest.mark.parametrize(
    ("headers", "text"),
    [
        (
            {"content-type": "text/html"},
            "<!DOCTYPE html><html><head><title>Just a moment...</title></head></html>",
        ),
        (
            {"x-amzn-waf-action": "captcha", "content-type": "text/html"},
            "<html><body>Verify</body></html>",
        ),
    ],
)
async def test_403_bot_challenge_raises_blocked_error(
    httpx_mock, make_client, headers, text
):
    httpx_mock.add_response(
        url=f"{BASE_URL}/blocked-403",
        status_code=403,
        headers=headers,
        text=text,
    )
    with pytest.raises(BlockedError) as excinfo:
        await make_client(settings=FakeSettings(max_retries=0)).request(
            "GET", "blocked-403"
        )
    assert not isinstance(excinfo.value, AuthError)
    assert excinfo.value.status_code == 403
    assert excinfo.value.response is not None


async def test_403_without_challenge_signals_still_raises_auth_error(
    httpx_mock, make_client
):
    httpx_mock.add_response(
        url=f"{BASE_URL}/forbidden",
        status_code=403,
        json={"error": "forbidden", "message": "Invalid API key"},
    )
    with pytest.raises(AuthError) as excinfo:
        await make_client(settings=FakeSettings(max_retries=0)).request(
            "GET", "forbidden"
        )
    assert not isinstance(excinfo.value, BlockedError)
    assert excinfo.value.status_code == 403


@pytest.mark.parametrize(
    ("status_code", "expected"),
    [
        (401, AuthError),
        (404, NotFoundError),
        (429, RateLimitError),
        (500, APIError),
    ],
)
async def test_other_error_statuses_do_not_convert_to_blocked_error(
    httpx_mock, make_client, status_code, expected
):
    httpx_mock.add_response(
        url=f"{BASE_URL}/status-{status_code}",
        status_code=status_code,
        headers={"x-amzn-waf-action": "captcha"},
        text="<!DOCTYPE html><html><head><title>Just a moment...</title></head></html>",
    )
    with pytest.raises(expected) as excinfo:
        await make_client(settings=FakeSettings(max_retries=0)).request(
            "GET", f"status-{status_code}"
        )
    assert not isinstance(excinfo.value, BlockedError)
    assert excinfo.value.status_code == status_code


async def test_injected_http_client_without_base_url_and_lifecycle(httpx_mock):
    httpx_mock.add_response(url=f"{BASE_URL}/ping", json={"ok": True})
    shared = httpx.AsyncClient()
    client = BaseApiClient(
        base_url=BASE_URL,
        settings=FakeSettings(user_agent="custom-agent/2.0"),
        unwrapper=FakeUnwrapper(),
        http_client=shared,
    )
    assert client.base_url == BASE_URL
    async with client:
        assert await client.get_json("ping") == {"ok": True}
    sent = httpx_mock.get_requests()[0]
    assert str(sent.url) == f"{BASE_URL}/ping"
    assert sent.headers["User-Agent"] == "custom-agent/2.0"
    # Caller-owned client must remain open after aclose().
    assert not shared.is_closed
    await shared.aclose()


async def test_owned_http_client_closed_by_context_manager(httpx_mock):
    httpx_mock.add_response(url=f"{BASE_URL}/ping", json={"ok": True})
    async with BaseApiClient(
        base_url=BASE_URL,
        settings=FakeSettings(),
        unwrapper=FakeUnwrapper(),
    ) as client:
        await client.get_json("ping")
        internal = client._http_client
    assert internal.is_closed


async def test_request_supports_data_content_and_timeout(httpx_mock, make_client):
    httpx_mock.add_response(url=f"{BASE_URL}/form", method="POST", json={"ok": True})
    httpx_mock.add_response(url=f"{BASE_URL}/raw", method="POST", json={"ok": True})
    client = make_client()
    await client.request("POST", "form", data={"a": "1"}, timeout=5.0)
    await client.request("POST", "raw", content=b"bytes", timeout=httpx.Timeout(5.0))
    requests = httpx_mock.get_requests()
    assert requests[0].content == b"a=1"
    assert requests[1].content == b"bytes"


async def test_client_credentials_token_fetch_and_refresh(httpx_mock, make_client):
    client = make_client(
        auth=ClientCredentialsAuth(
            "id", "secret", "https://auth.test/token", user_agent="myclient/1.0"
        )
    )
    httpx_mock.add_response(
        url="https://auth.test/token", json={"access_token": "tok1", "expires_in": 3600}
    )
    httpx_mock.add_response(url=f"{BASE_URL}/works", json={"results": []})
    await client.request("GET", "works")
    token_requests = [
        r for r in httpx_mock.get_requests() if str(r.url) == "https://auth.test/token"
    ]
    assert len(token_requests) == 1
    assert token_requests[0].headers["User-Agent"] == "myclient/1.0"
    sent = [r for r in httpx_mock.get_requests() if str(r.url).startswith(BASE_URL)]
    assert sent[0].headers["Authorization"] == "Bearer tok1"

    # Force expiry: the next request must fetch a fresh token.
    auth = client._auth
    assert isinstance(auth, ClientCredentialsAuth)
    auth._token_expires_at = time.monotonic() - 1
    httpx_mock.add_response(
        url="https://auth.test/token", json={"access_token": "tok2", "expires_in": 3600}
    )
    httpx_mock.add_response(url=f"{BASE_URL}/works", json={"results": []})
    await client.request("GET", "works")
    token_requests = [
        r for r in httpx_mock.get_requests() if str(r.url) == "https://auth.test/token"
    ]
    assert len(token_requests) == 2
    sent = [r for r in httpx_mock.get_requests() if str(r.url).startswith(BASE_URL)]
    assert sent[-1].headers["Authorization"] == "Bearer tok2"
    await client.aclose()


async def test_client_credentials_error_and_expiry_edge_cases(httpx_mock, make_client):
    # Non-JSON 200 raises AuthError (not JSONDecodeError).
    httpx_mock.add_response(url="https://auth.test/bad-json", text="<html>err</html>")
    bad_json_client = make_client(
        auth=ClientCredentialsAuth("id", "secret", "https://auth.test/bad-json")
    )
    with pytest.raises(AuthError):
        await bad_json_client.request("GET", "works")
    await bad_json_client.aclose()

    # HTTP 401 from token endpoint attaches response & body to AuthError.
    httpx_mock.add_response(
        url="https://auth.test/denied",
        status_code=401,
        json={"error": "invalid_client"},
    )
    denied_client = make_client(
        auth=ClientCredentialsAuth("id", "secret", "https://auth.test/denied")
    )
    with pytest.raises(AuthError) as excinfo:
        await denied_client.request("GET", "works")
    assert excinfo.value.status_code == 401
    assert excinfo.value.body == {"error": "invalid_client"}
    await denied_client.aclose()

    # expires_in=0 means expired immediately; short expires_in=10 caches with clamped buffer.
    httpx_mock.add_response(
        url="https://auth.test/short", json={"access_token": "t0", "expires_in": 0}
    )
    httpx_mock.add_response(
        url="https://auth.test/short", json={"access_token": "t1", "expires_in": 10}
    )
    httpx_mock.add_response(url=f"{BASE_URL}/w", json={}, is_reusable=True)
    short_client = make_client(
        auth=ClientCredentialsAuth("id", "secret", "https://auth.test/short")
    )
    await short_client.request("GET", "w")
    await short_client.request("GET", "w")
    await short_client.request("GET", "w")
    token_posts = [
        r for r in httpx_mock.get_requests() if str(r.url) == "https://auth.test/short"
    ]
    assert len(token_posts) == 2
    await short_client.aclose()


async def test_client_credentials_concurrent_refresh_runs_once(httpx_mock, make_client):
    httpx_mock.add_response(
        url="https://auth.test/once",
        json={"access_token": "shared", "expires_in": 3600},
    )
    httpx_mock.add_response(url=f"{BASE_URL}/w", json={}, is_reusable=True)
    client = make_client(
        auth=ClientCredentialsAuth("id", "secret", "https://auth.test/once")
    )
    await _concurrency.run_bounded(
        lambda _: client.request("GET", "w"), [1, 2, 3, 4], concurrency=4
    )
    token_posts = [
        r for r in httpx_mock.get_requests() if str(r.url) == "https://auth.test/once"
    ]
    assert len(token_posts) == 1
    await client.aclose()


def test_client_credentials_requires_configuration():
    with pytest.raises(ConfigurationError):
        ClientCredentialsAuth("", "secret", "https://auth.test/token")


async def test_query_parameter_auth(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/works?api_key=secret", json={"results": []}
    )
    client = make_client(auth=QueryParameterAuth("api_key", "secret"))
    await client.request("GET", "works")


async def test_header_auth(httpx_mock, make_client):
    httpx_mock.add_response(url=f"{BASE_URL}/works", json={"results": []})
    client = make_client(auth=HeaderAuth("Crossref-Plus-API-Token", "tok"))
    await client.request("GET", "works")
    sent = httpx_mock.get_requests()
    assert sent[0].headers["Crossref-Plus-API-Token"] == "tok"


async def test_static_token_auth_bearer():
    auth = StaticTokenAuth("tok")
    request = httpx.Request("GET", "https://x.test/api")
    await auth.async_authenticate(request)
    assert request.headers["Authorization"] == "Bearer tok"
    with pytest.raises(ConfigurationError):
        StaticTokenAuth("")


def test_validate_model_helper():
    widget = validate_model(Widget, {"id": "w1", "title": "Ok"})
    assert widget.id == "w1"
    with pytest.raises(ValidationError) as excinfo:
        validate_model(Widget, {"title": 123})
    assert excinfo.value.raw == {"title": 123}
    assert excinfo.value.model_name == "Widget"


async def test_idempotent_retry_policy_and_retry_override(httpx_mock, make_client):
    client = make_client(settings=FakeSettings(max_retries=2, max_retry_wait=0.0))

    # Non-idempotent POST and PATCH do not retry by default.
    httpx_mock.add_response(url=f"{BASE_URL}/items", method="POST", status_code=503)
    with pytest.raises(APIError):
        await client.request("POST", "items", json={"x": 1})
    assert len(httpx_mock.get_requests(method="POST")) == 1

    httpx_mock.add_response(url=f"{BASE_URL}/items/1", method="PATCH", status_code=503)
    with pytest.raises(APIError):
        await client.request("PATCH", "items/1", json={"x": 2})
    assert len(httpx_mock.get_requests(method="PATCH")) == 1

    # Explicit retry=True enables retries on POST (e.g. read-only POST batch APIs).
    httpx_mock.add_response(
        url=f"{BASE_URL}/batch",
        method="POST",
        status_code=503,
        headers={"Retry-After": "0"},
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/batch", method="POST", json={"results": []}
    )
    response = await client.request("POST", "batch", json={"ids": ["1"]}, retry=True)
    assert response.status_code == 200
    assert len(httpx_mock.get_requests(url=f"{BASE_URL}/batch")) == 2

    # Idempotent PUT/DELETE retry by default.
    httpx_mock.add_response(
        url=f"{BASE_URL}/items/1",
        method="PUT",
        status_code=503,
        headers={"Retry-After": "0"},
    )
    httpx_mock.add_response(url=f"{BASE_URL}/items/1", method="PUT", json={"ok": True})
    assert (await client.request("PUT", "items/1", json={"x": 1})).status_code == 200
    assert len(httpx_mock.get_requests(method="PUT")) == 2

    # Explicit retry=False disables retries even on GET.
    httpx_mock.add_response(url=f"{BASE_URL}/noretry", method="GET", status_code=503)
    with pytest.raises(APIError):
        await client.request("GET", "noretry", retry=False)
    assert len(httpx_mock.get_requests(url=f"{BASE_URL}/noretry")) == 1


async def test_owned_http_client_limits_redirects_and_connect_timeout(monkeypatch):
    captured: dict[str, Any] = {}
    orig_limits = httpx.Limits

    def spy_limits(*args: Any, **kwargs: Any) -> httpx.Limits:
        captured["limits_kwargs"] = kwargs
        return orig_limits(*args, **kwargs)

    monkeypatch.setattr(httpx, "Limits", spy_limits)

    client_default = BaseApiClient(
        base_url=BASE_URL,
        settings=FakeSettings(max_concurrency=4),
        unwrapper=FakeUnwrapper(),
    )
    try:
        assert client_default._http_client.follow_redirects is False
        assert captured["limits_kwargs"] == {
            "max_connections": 20,
            "max_keepalive_connections": 10,
        }
        assert client_default._http_client.timeout == httpx.Timeout(30.0)
    finally:
        await client_default.aclose()

    client_custom = BaseApiClient(
        base_url=BASE_URL,
        settings=FakeSettings(
            timeout=45.0,
            connect_timeout=5.0,
            follow_redirects=True,
            max_concurrency=25,
        ),
        unwrapper=FakeUnwrapper(),
    )
    try:
        assert client_custom._http_client.follow_redirects is True
        assert captured["limits_kwargs"] == {
            "max_connections": 50,
            "max_keepalive_connections": 25,
        }
        assert client_custom._http_client.timeout == httpx.Timeout(45.0, connect=5.0)
    finally:
        await client_custom.aclose()


async def test_basic_auth_header_and_validation(httpx_mock, make_client):
    httpx_mock.add_response(url=f"{BASE_URL}/works", json={"results": []})
    auth = BasicAuth("repo_user", "s3cr3t")
    assert auth.redacted_headers == frozenset({"authorization"})
    assert auth.redacted_query_params == frozenset()
    client = make_client(auth=auth)
    await client.request("GET", "works")
    expected = base64.b64encode(b"repo_user:s3cr3t").decode("ascii")
    assert httpx_mock.get_requests()[0].headers["Authorization"] == f"Basic {expected}"
    await client.aclose()

    with pytest.raises(ConfigurationError):
        BasicAuth("", "pw")
    with pytest.raises(ConfigurationError):
        BasicAuth("user", "")


async def test_client_credentials_scope_post_method_http_client_and_invalidate(
    httpx_mock, make_client
):
    shared_http = httpx.AsyncClient()
    auth = ClientCredentialsAuth(
        "cid",
        "csec",
        "https://auth.test/orcid",
        scope="/read-public",
        token_auth_method="post",
        timeout=12.0,
        http_client=shared_http,
    )
    httpx_mock.add_response(
        url="https://auth.test/orcid",
        json={"access_token": "tok_a", "expires_in": 3600},
    )
    httpx_mock.add_response(url=f"{BASE_URL}/works", json={"results": []})
    client = make_client(auth=auth)
    await client.request("GET", "works")

    token_req = [
        r for r in httpx_mock.get_requests() if str(r.url) == "https://auth.test/orcid"
    ][0]
    assert "Authorization" not in token_req.headers
    form = parse_qs(token_req.content.decode())
    assert form == {
        "grant_type": ["client_credentials"],
        "scope": ["/read-public"],
        "client_id": ["cid"],
        "client_secret": ["csec"],
    }

    # invalidate_token forces a fresh fetch on the next request.
    auth.invalidate_token()
    httpx_mock.add_response(
        url="https://auth.test/orcid",
        json={"access_token": "tok_b", "expires_in": 3600},
    )
    httpx_mock.add_response(url=f"{BASE_URL}/works", json={"results": []})
    await client.request("GET", "works")
    api_reqs = [r for r in httpx_mock.get_requests() if str(r.url).startswith(BASE_URL)]
    assert api_reqs[-1].headers["Authorization"] == "Bearer tok_b"

    # Caller-owned http_client must remain open after aclose().
    await client.aclose()
    assert not shared_http.is_closed
    await shared_http.aclose()

    with pytest.raises(ConfigurationError):
        ClientCredentialsAuth(
            "id",
            "sec",
            "https://auth.test/t",
            token_auth_method=cast(Any, "invalid"),
        )


def test_client_credentials_invalid_method_and_timeout():
    with pytest.raises(ConfigurationError):
        ClientCredentialsAuth("id", "sec", "https://auth.test/t", timeout=0)
    with pytest.raises(ConfigurationError):
        ClientCredentialsAuth("id", "sec", "https://auth.test/t", timeout=float("inf"))


async def test_refresh_token_auth_lifecycle_rotation_and_errors(
    httpx_mock, make_client
):
    shared_http = httpx.AsyncClient()
    auth = RefreshTokenAuth(
        "https://auth.test/refresh",
        "rt_initial",
        client_id="cid",
        client_secret="csec",
        scope="read",
        timeout=20.0,
        http_client=shared_http,
    )
    httpx_mock.add_response(
        url="https://auth.test/refresh",
        json={
            "access_token": "at_1",
            "expires_in": 3600,
            "refresh_token": "rt_rotated",
        },
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/works", json={"results": []}, is_reusable=True
    )
    client = make_client(auth=auth)
    await client.request("GET", "works")
    await client.request("GET", "works")  # cached

    refresh_reqs = [
        r
        for r in httpx_mock.get_requests()
        if str(r.url) == "https://auth.test/refresh"
    ]
    assert len(refresh_reqs) == 1
    assert parse_qs(refresh_reqs[0].content.decode()) == {
        "grant_type": ["refresh_token"],
        "refresh_token": ["rt_initial"],
        "client_id": ["cid"],
        "client_secret": ["csec"],
        "scope": ["read"],
    }

    # After invalidation, uses the rotated refresh token.
    auth.invalidate_token()
    httpx_mock.add_response(
        url="https://auth.test/refresh",
        json={"access_token": "at_2", "expires_in": 3600},
    )
    await client.request("GET", "works")
    refresh_reqs = [
        r
        for r in httpx_mock.get_requests()
        if str(r.url) == "https://auth.test/refresh"
    ]
    assert len(refresh_reqs) == 2
    assert parse_qs(refresh_reqs[1].content.decode())["refresh_token"] == ["rt_rotated"]

    await client.aclose()
    assert not shared_http.is_closed
    await shared_http.aclose()

    # Error wrapping: 400 from token endpoint raises AuthError with body.
    httpx_mock.add_response(
        url="https://auth.test/bad-refresh",
        status_code=400,
        json={"error": "invalid_grant"},
    )
    bad_client = make_client(
        auth=RefreshTokenAuth("https://auth.test/bad-refresh", "expired_rt")
    )
    with pytest.raises(AuthError) as excinfo:
        await bad_client.request("GET", "works")
    assert excinfo.value.body == {"error": "invalid_grant"}
    await bad_client.aclose()

    with pytest.raises(ConfigurationError):
        RefreshTokenAuth("", "rt")
    with pytest.raises(ConfigurationError):
        RefreshTokenAuth("https://auth.test/r", "")
    with pytest.raises(ConfigurationError):
        RefreshTokenAuth("https://auth.test/r", "rt", client_id="")
    with pytest.raises(ConfigurationError):
        RefreshTokenAuth("https://auth.test/r", "rt", timeout=-5)


async def test_single_retry_on_401_token_refresh(httpx_mock, make_client):
    auth = ClientCredentialsAuth("id", "sec", "https://auth.test/401")
    httpx_mock.add_response(
        url="https://auth.test/401",
        json={"access_token": "stale_tok", "expires_in": 3600},
    )
    httpx_mock.add_response(
        url="https://auth.test/401",
        json={"access_token": "fresh_tok", "expires_in": 3600},
    )
    httpx_mock.add_response(url=f"{BASE_URL}/protected", status_code=401, json={})
    httpx_mock.add_response(url=f"{BASE_URL}/protected", json={"ok": True})

    client = make_client(auth=auth, settings=FakeSettings(max_retries=0))
    response = await client.request("GET", "protected")
    assert response.status_code == 200
    api_reqs = [
        r for r in httpx_mock.get_requests() if str(r.url) == f"{BASE_URL}/protected"
    ]
    assert [r.headers["Authorization"] for r in api_reqs] == [
        "Bearer stale_tok",
        "Bearer fresh_tok",
    ]
    await client.aclose()

    # Persistent 401 only retries once and then raises AuthError.
    auth2 = ClientCredentialsAuth("id", "sec", "https://auth.test/401-fail")
    httpx_mock.add_response(
        url="https://auth.test/401-fail",
        json={"access_token": "bad1", "expires_in": 3600},
    )
    httpx_mock.add_response(
        url="https://auth.test/401-fail",
        json={"access_token": "bad2", "expires_in": 3600},
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/revoked", status_code=401, json={"error": "revoked"}
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/revoked", status_code=401, json={"error": "revoked"}
    )
    client2 = make_client(auth=auth2, settings=FakeSettings(max_retries=0))
    with pytest.raises(AuthError):
        await client2.request("GET", "revoked")
    assert len(httpx_mock.get_requests(url=f"{BASE_URL}/revoked")) == 2
    await client2.aclose()


async def test_custom_auth_redaction_in_logs_and_errors(
    httpx_mock, make_client, caplog
):
    assert NoAuth().redacted_query_params == frozenset()
    assert NoAuth().redacted_headers == frozenset()
    assert StaticTokenAuth("t").redacted_headers == frozenset({"authorization"})

    # Custom query param name not in built-in regex is redacted in logs AND errors.
    qp_auth = QueryParameterAuth("custom_cred", "ultra_secret_val")
    assert qp_auth.redacted_query_params == frozenset({"custom_cred"})
    httpx_mock.add_response(
        url=f"{BASE_URL}/secret-qp?custom_cred=ultra_secret_val",
        status_code=500,
        json={"error": "boom"},
    )
    client = make_client(auth=qp_auth, settings=FakeSettings(max_retries=0))
    with (
        caplog.at_level(logging.DEBUG, logger="bibliofabric"),
        pytest.raises(APIError) as excinfo,
    ):
        await client.request("GET", "secret-qp")
    assert "ultra_secret_val" not in str(excinfo.value)
    assert "custom_cred=***" in str(excinfo.value)
    assert "ultra_secret_val" not in caplog.text
    assert "custom_cred=***" in caplog.text

    # Custom header name not containing built-in markers is redacted in debug logs.
    caplog.clear()
    hdr_auth = HeaderAuth("X-Custom-Pass", "hdr_secret_val")
    assert hdr_auth.redacted_headers == frozenset({"x-custom-pass"})
    httpx_mock.add_response(url=f"{BASE_URL}/secret-hdr", json={"ok": True})
    client2 = make_client(auth=hdr_auth)
    with caplog.at_level(logging.DEBUG, logger="bibliofabric"):
        await client2.request("GET", "secret-hdr")
    assert "hdr_secret_val" not in caplog.text
    assert "'x-custom-pass': '***'" in caplog.text


async def test_response_listener_sees_retried_and_error_bodies(httpx_mock, make_client):
    bodies: list[tuple[int, bytes]] = []
    httpx_mock.add_response(url=f"{BASE_URL}/flaky", status_code=503, text="busy")
    httpx_mock.add_response(url=f"{BASE_URL}/flaky", json={"ok": True})
    httpx_mock.add_response(url=f"{BASE_URL}/missing", status_code=404, text="gone")
    client = make_client(settings=FakeSettings(max_retries=1, max_retry_wait=0))
    client.add_response_listener(lambda r: bodies.append((r.status_code, r.content)))

    await client.request("GET", "flaky")
    with pytest.raises(NotFoundError):
        await client.request("GET", "missing")

    assert bodies == [(503, b"busy"), (200, b'{"ok":true}'), (404, b"gone")]


async def test_on_response_hook_and_stream(httpx_mock):
    observed: list[tuple[int, str | None]] = []

    class _ObservingClient(BaseApiClient):
        def _on_response(self, response: httpx.Response) -> None:
            observed.append(
                (response.status_code, response.headers.get("X-RateLimit-Remaining"))
            )

    httpx_mock.add_response(
        url=f"{BASE_URL}/ok",
        headers={"X-RateLimit-Remaining": "99"},
        json={"ok": True},
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/missing",
        status_code=404,
        headers={"X-RateLimit-Remaining": "98"},
        json={"error": "gone"},
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/download?v=1",
        headers={"X-RateLimit-Remaining": "97"},
        content=b"hello stream",
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/bad-stream",
        status_code=404,
        headers={"X-RateLimit-Remaining": "96"},
        json={"message": "file not found"},
    )

    client = _ObservingClient(
        base_url=BASE_URL,
        settings=FakeSettings(max_retries=0),
        unwrapper=FakeUnwrapper(),
        auth=StaticTokenAuth("tok"),
    )
    try:
        await client.request("GET", "ok")
        with pytest.raises(NotFoundError):
            await client.request("GET", "missing")

        async with client.stream("GET", "download", params={"v": "1"}) as resp:
            assert resp.request.headers["Authorization"] == "Bearer tok"
            chunks = [chunk async for chunk in resp.aiter_bytes()]
        assert b"".join(chunks) == b"hello stream"

        async def _open_bad_stream() -> None:
            async with client.stream("GET", "bad-stream"):
                pass

        with pytest.raises(NotFoundError) as excinfo:
            await _open_bad_stream()
        assert excinfo.value.body == {"message": "file not found"}
        assert "file not found" in str(excinfo.value)
    finally:
        await client.aclose()

    assert observed == [(200, "99"), (404, "98"), (200, "97"), (404, "96")]


async def test_stream_refreshes_token_once_on_401(httpx_mock, make_client):
    auth = ClientCredentialsAuth("id", "sec", "https://auth.test/stream-401")
    httpx_mock.add_response(
        url="https://auth.test/stream-401",
        json={"access_token": "old", "expires_in": 3600},
    )
    httpx_mock.add_response(
        url="https://auth.test/stream-401",
        json={"access_token": "new", "expires_in": 3600},
    )
    httpx_mock.add_response(url=f"{BASE_URL}/file", status_code=401, json={})
    httpx_mock.add_response(url=f"{BASE_URL}/file", content=b"payload")

    client = make_client(auth=auth, settings=FakeSettings(max_retries=0))
    async with client.stream("GET", "file") as resp:
        chunks = [chunk async for chunk in resp.aiter_bytes()]
    assert b"".join(chunks) == b"payload"
    await client.aclose()


class _AcceptPinnedClient(BaseApiClient):
    @property
    def _default_headers(self) -> Mapping[str, str]:
        return {"Accept": "application/vnd.orcid+json"}


async def test_default_headers_sent_and_overridden_per_call(httpx_mock, make_client):
    httpx_mock.add_response(url=f"{BASE_URL}/record", json={"ok": True})
    httpx_mock.add_response(url=f"{BASE_URL}/xml", json={"ok": True})
    httpx_mock.add_response(url=f"{BASE_URL}/file", content=b"<record/>")

    client = _AcceptPinnedClient(
        base_url=BASE_URL,
        settings=FakeSettings(max_retries=0),
        unwrapper=FakeUnwrapper(),
    )
    try:
        await client.request("GET", "record")
        await client.request("GET", "xml", headers={"accept": "application/xml"})
        async with client.stream("GET", "file", follow_redirects=True) as response:
            await response.aread()
    finally:
        await client.aclose()

    record, xml, streamed = httpx_mock.get_requests()
    assert record.headers["Accept"] == "application/vnd.orcid+json"
    # A per-call header replaces the default instead of duplicating it.
    assert xml.headers.get_list("accept") == ["application/xml"]
    assert streamed.headers["Accept"] == "application/vnd.orcid+json"
    assert dict(make_client()._default_headers) == {}


async def test_redirect_loop_raises_network_error(httpx_mock, make_client, tmp_path):
    client = make_client(settings=FakeSettings(max_retries=0))
    redirect = {"Location": f"{BASE_URL}/resolve"}
    hops = client._http_client.max_redirects + 1
    for _ in range(hops):
        httpx_mock.add_response(
            url=f"{BASE_URL}/resolve", status_code=302, headers=redirect
        )
    with pytest.raises(NetworkError, match="redirect limit") as error:
        await client.request("GET", "resolve", follow_redirects=True)
    assert isinstance(error.value.__cause__, httpx.TooManyRedirects)
    for _ in range(hops):
        httpx_mock.add_response(
            url=f"{BASE_URL}/resolve", status_code=302, headers=redirect
        )
    with pytest.raises(NetworkError):
        await client.download("resolve", tmp_path / "never-written.bin")


async def test_follow_redirects_overrides_the_setting_per_call(httpx_mock, make_client):
    redirect = {"Location": f"{BASE_URL}/landing"}
    for _ in range(3):
        httpx_mock.add_response(
            url=f"{BASE_URL}/resolve", status_code=302, headers=redirect
        )
    httpx_mock.add_response(url=f"{BASE_URL}/landing", json={"landed": True})
    httpx_mock.add_response(url=f"{BASE_URL}/landing", content=b"file")

    # With the default setting (False) a call opts in to following.
    client = make_client(settings=FakeSettings(max_retries=0))
    response = await client.request("GET", "resolve")
    assert response.status_code == 302
    assert response.headers["Location"] == f"{BASE_URL}/landing"
    response = await client.request("GET", "resolve", follow_redirects=True)
    assert response.json() == {"landed": True}
    async with client.stream("GET", "resolve", follow_redirects=True) as response:
        assert await response.aread() == b"file"
    assert len(httpx_mock.get_requests()) == 5

    # With the setting on, a call opts out to read the 3xx itself.
    for _ in range(2):
        httpx_mock.add_response(
            url=f"{BASE_URL}/resolve", status_code=302, headers=redirect
        )
    httpx_mock.add_response(url=f"{BASE_URL}/landing", json={"landed": True})
    following = BaseApiClient(
        base_url=BASE_URL,
        settings=FakeSettings(max_retries=0, follow_redirects=True),
        unwrapper=FakeUnwrapper(),
    )
    try:
        response = await following.request("GET", "resolve")
        assert response.json() == {"landed": True}
        response = await following.request("GET", "resolve", follow_redirects=False)
        assert response.status_code == 302
    finally:
        await following.aclose()


class _UAPinnedClient(BaseApiClient):
    @property
    def _default_headers(self) -> Mapping[str, str]:
        return {"User-Agent": "family-client/1.0"}


async def test_default_user_agent_wins_over_injected_fallback(httpx_mock):
    httpx_mock.add_response(url=f"{BASE_URL}/ping", json={"ok": True})
    shared = httpx.AsyncClient()  # caller-owned; default UA is python-httpx/...
    client = _UAPinnedClient(
        base_url=BASE_URL,
        settings=FakeSettings(),
        unwrapper=FakeUnwrapper(),
        http_client=shared,
    )
    try:
        await client.get_json("ping")
    finally:
        await client.aclose()
        await shared.aclose()
    sent = httpx_mock.get_requests()[0]
    assert sent.headers["User-Agent"] == "family-client/1.0"


async def test_get_json_forwards_follow_redirects_and_retry(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/resolve",
        status_code=302,
        headers={"Location": f"{BASE_URL}/landing"},
    )
    httpx_mock.add_response(url=f"{BASE_URL}/landing", json={"ok": True})
    httpx_mock.add_response(
        url=f"{BASE_URL}/flaky", status_code=500, json={"error": "boom"}
    )
    client = make_client(settings=FakeSettings(max_retries=0))
    assert await client.get_json("resolve", follow_redirects=True) == {"ok": True}
    # retry=False must reach request(): exactly one request, no retries.
    with pytest.raises(APIError):
        await client.get_json("flaky", retry=False)
    assert len(httpx_mock.get_requests()) == 3


async def test_cross_origin_redirect_drops_auth_headers_and_params(
    httpx_mock, make_client
):
    httpx_mock.add_response(
        url=f"{BASE_URL}/start",
        status_code=302,
        headers={"Location": "https://other.example/landing?next=1"},
    )
    httpx_mock.add_response(url="https://other.example/landing?next=1", json={"ok": 1})
    client = make_client(
        auth=HeaderAuth("X-Api-Key", "secret"),
        settings=FakeSettings(max_retries=0, follow_redirects=True),
    )
    try:
        response = await client.request(
            "GET",
            "start",
            headers={"Authorization": "Bearer caller"},
            follow_redirects=True,
        )
    finally:
        await client.aclose()
    assert response.json() == {"ok": 1}
    first, second = httpx_mock.get_requests()
    assert first.headers["X-Api-Key"] == "secret"
    assert "x-api-key" not in second.headers
    # The caller-supplied Authorization header follows the httpx rule: dropped.
    assert "authorization" not in second.headers


async def test_cross_origin_redirect_drops_query_parameter_auth(
    httpx_mock, make_client
):
    # httpx drops Authorization on cross-origin redirects but keeps query
    # parameters, so the rebuild from the pre-auth template is what must
    # keep a query credential from reaching the second host.
    httpx_mock.add_response(
        url=f"{BASE_URL}/start?api_key=secret",
        status_code=302,
        headers={"Location": "https://other.example/landing"},
    )
    httpx_mock.add_response(url="https://other.example/landing", json={"ok": 1})
    client = make_client(
        auth=QueryParameterAuth("api_key", "secret"),
        settings=FakeSettings(max_retries=0, follow_redirects=True),
    )
    try:
        response = await client.request("GET", "start", follow_redirects=True)
    finally:
        await client.aclose()
    assert response.json() == {"ok": 1}
    first, second = httpx_mock.get_requests()
    assert first.url.params["api_key"] == "secret"
    assert "api_key" not in second.url.params


async def test_same_origin_redirect_keeps_auth_headers(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/start",
        status_code=302,
        headers={"Location": f"{BASE_URL}/landing"},
    )
    httpx_mock.add_response(url=f"{BASE_URL}/landing", json={"ok": 1})
    client = make_client(
        auth=HeaderAuth("X-Api-Key", "secret"),
        settings=FakeSettings(max_retries=0, follow_redirects=True),
    )
    try:
        response = await client.request("GET", "start", follow_redirects=True)
    finally:
        await client.aclose()
    assert response.json() == {"ok": 1}
    _, second = httpx_mock.get_requests()
    assert second.headers["X-Api-Key"] == "secret"


async def test_same_origin_redirects_keep_query_parameter_auth(httpx_mock, make_client):
    """Location seldom repeats the credential; every same-origin hop needs it."""
    httpx_mock.add_response(
        url=f"{BASE_URL}/start?q=x&api_key=secret",
        status_code=302,
        headers={"Location": f"{BASE_URL}/middle?a=b%20c"},
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/middle?a=b%20c&api_key=secret",
        status_code=302,
        headers={"Location": "https://other.example/end"},
    )
    httpx_mock.add_response(url="https://other.example/end", json={"ok": 1})
    client = make_client(
        auth=QueryParameterAuth("api_key", "secret"),
        settings=FakeSettings(max_retries=0),
    )
    try:
        response = await client.request(
            "GET", "start", params={"q": "x"}, follow_redirects=True
        )
    finally:
        await client.aclose()
    assert response.json() == {"ok": 1}
    assert httpx_mock.get_requests()[1].url.query == b"a=b%20c&api_key=secret"


async def test_redirect_hops_carry_the_client_cookie_jar(httpx_mock, make_client):
    # Following hop by hop must keep what httpx does on a redirect: the cookie
    # jar fills the Cookie header with the cookies stored for the next host.
    cookie = {"Set-Cookie": "session=abc; Path=/"}
    httpx_mock.add_response(
        url=f"{BASE_URL}/start",
        status_code=302,
        headers={"Location": f"{BASE_URL}/landing#top", **cookie},
    )
    httpx_mock.add_response(url=f"{BASE_URL}/landing", json={"ok": 1})
    httpx_mock.add_response(
        url=f"{BASE_URL}/away",
        status_code=302,
        headers={"Location": "https://other.example/landing", **cookie},
    )
    httpx_mock.add_response(url="https://other.example/landing", json={"ok": 2})
    client = make_client(settings=FakeSettings(max_retries=0, follow_redirects=True))
    try:
        await client.request("GET", "start", follow_redirects=True)
        await client.request("GET", "away", follow_redirects=True)
    finally:
        await client.aclose()
    same_origin, cross_origin = httpx_mock.get_requests()[1::2]
    assert same_origin.headers["Cookie"] == "session=abc"
    assert "cookie" not in cross_origin.headers


async def test_stream_cross_origin_redirect_drops_auth_headers(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/file",
        status_code=302,
        headers={"Location": "https://other.example/file"},
    )
    httpx_mock.add_response(url="https://other.example/file", content=b"payload")
    client = make_client(
        auth=HeaderAuth("X-Api-Key", "secret"),
        settings=FakeSettings(max_retries=0, follow_redirects=True),
    )
    try:
        async with client.stream("GET", "file", follow_redirects=True) as response:
            body = await response.aread()
    finally:
        await client.aclose()
    assert body == b"payload"
    _, second = httpx_mock.get_requests()
    assert "x-api-key" not in second.headers


def test_invalidate_token_only_clears_the_failed_token():
    auth = ClientCredentialsAuth("id", "sec", "https://auth.test/token")
    auth._access_token = "fresh"
    # A concurrent 401 for the previous token must not discard the fresh one.
    auth.invalidate_token("stale")
    assert auth._access_token == "fresh"
    auth.invalidate_token("fresh")
    assert auth._access_token is None
    # Without a failed token the cache always clears.
    auth._access_token = "tok"
    auth.invalidate_token()
    assert auth._access_token is None


async def test_injected_http_client_base_url_does_not_divert_requests(httpx_mock):
    httpx_mock.add_response(url=f"{BASE_URL}/ping", json={"ok": True})
    diverted = httpx.AsyncClient(base_url="https://diverted.test/api")
    client = BaseApiClient(
        base_url=BASE_URL,
        settings=FakeSettings(),
        unwrapper=FakeUnwrapper(),
        http_client=diverted,
    )
    try:
        assert await client.get_json("ping") == {"ok": True}
    finally:
        await diverted.aclose()
    assert str(httpx_mock.get_requests()[0].url) == f"{BASE_URL}/ping"


async def test_a_listener_exception_propagates_without_a_retry(httpx_mock, make_client):
    """A broken listener surfaces as itself; the upstream call is not retried."""
    httpx_mock.add_response(url=f"{BASE_URL}/ok", json={"ok": True})
    client = make_client(settings=FakeSettings(max_retries=3, max_retry_wait=0))

    def broken(response: httpx.Response) -> None:
        raise RuntimeError("listener boom")

    client.add_response_listener(broken)
    with pytest.raises(RuntimeError, match="listener boom"):
        await client.request("GET", "ok")
    assert len(httpx_mock.get_requests()) == 1


async def test_a_listener_network_error_is_not_mapped_or_retried(
    httpx_mock, make_client
):
    """A listener raising httpx.RequestError is not translated to NetworkError."""
    httpx_mock.add_response(url=f"{BASE_URL}/ok", json={"ok": True})
    client = make_client(settings=FakeSettings(max_retries=3, max_retry_wait=0))
    client.add_response_listener(
        lambda response: (_ for _ in ()).throw(httpx.ConnectError("from listener"))
    )
    with pytest.raises(httpx.ConnectError, match="from listener"):
        await client.request("GET", "ok")
    assert len(httpx_mock.get_requests()) == 1


async def test_quota_is_observed_before_the_listeners_run(httpx_mock, make_client):
    """The limiter has seen the quota headers by the time a listener runs."""
    httpx_mock.add_response(url=f"{BASE_URL}/ok", json={"ok": True})
    observed: list[bool] = []

    class _SpyClient(BaseApiClient):
        def _observe_quota(self, request, response):
            observed.append(True)
            super()._observe_quota(request, response)

    client = _SpyClient(
        base_url=BASE_URL,
        settings=FakeSettings(),
        unwrapper=FakeUnwrapper(),
        http_client=httpx.AsyncClient(base_url=BASE_URL),
    )
    client.add_response_listener(
        lambda response: observed.append(False) if not observed else None
    )
    try:
        await client.request("GET", "ok")
    finally:
        await client.aclose()
    # _observe_quota ran (True) before the listener appended anything after it.
    assert observed == [True]


async def test_a_streamed_error_body_arrives_read(httpx_mock, make_client):
    """A streamed 404 body is read before the listeners run."""
    httpx_mock.add_response(url=f"{BASE_URL}/missing", status_code=404, text="gone")
    bodies: list[bytes] = []
    client = make_client(settings=FakeSettings(max_retries=0))
    client.add_response_listener(lambda response: bodies.append(response.content))
    with pytest.raises(NotFoundError):
        async with client.stream("GET", "missing"):
            pass
    assert bodies == [b"gone"]


async def test_remove_response_listener(httpx_mock, make_client):
    httpx_mock.add_response(url=f"{BASE_URL}/ok", json={"ok": True})
    httpx_mock.add_response(url=f"{BASE_URL}/ok", json={"ok": True})
    client = make_client(settings=FakeSettings(max_retries=0))
    seen: list[int] = []
    listener = lambda response: seen.append(1)  # noqa: E731
    client.add_response_listener(listener)
    await client.request("GET", "ok")
    client.remove_response_listener(listener)
    with pytest.raises(ValueError):
        client.remove_response_listener(listener)
    await client.request("GET", "ok")
    assert seen == [1]


async def test_aclose_clears_the_response_listeners(make_client):
    client = make_client(settings=FakeSettings(max_retries=0))
    client.add_response_listener(lambda response: None)
    await client.aclose()
    assert not client._response_listeners


async def test_max_retry_timeout_bounds_large_retry_after_and_stops(
    httpx_mock, make_client
):
    for _ in range(2):
        httpx_mock.add_response(
            url=f"{BASE_URL}/slow",
            status_code=429,
            headers={"Retry-After": "300"},
            json={},
        )
    client = make_client(
        settings=FakeSettings(
            max_retries=5,
            max_retry_wait=60.0,
            max_retry_timeout=0.15,
        )
    )
    started = time.monotonic()
    with pytest.raises(RateLimitError):
        await client.request("GET", "slow")
    elapsed = time.monotonic() - started
    assert elapsed < 1.0
    assert len(httpx_mock.get_requests()) == 2


def test_retry_wait_clamps_to_max_retry_timeout():
    request = httpx.Request("GET", f"{BASE_URL}/works")
    response = httpx.Response(429, headers={"Retry-After": "300"}, request=request)
    error = RateLimitError("limited", response=response)
    wait = _RetryAfterWait(max_retry_wait=60.0, max_retry_timeout=5.0)
    state = _retry_wait_state(error)
    state.start_time = time.monotonic() - 3.5
    delay = wait(state)
    assert 0.0 <= delay <= 1.6


async def test_disable_retries_context_manager(httpx_mock, make_client):
    httpx_mock.add_response(
        url=f"{BASE_URL}/fail",
        status_code=503,
        headers={"Retry-After": "0"},
        json={},
    )
    httpx_mock.add_response(
        url=f"{BASE_URL}/recover",
        status_code=503,
        headers={"Retry-After": "0"},
        json={},
    )
    httpx_mock.add_response(url=f"{BASE_URL}/recover", json={"ok": True})
    client = make_client(settings=FakeSettings(max_retries=2))
    with disable_retries(), pytest.raises(APIError):
        await client.request("GET", "fail")
    assert len(httpx_mock.get_requests()) == 1
    # Outside the context manager, retries are restored.
    response = await client.request("GET", "recover")
    assert response.status_code == 200
    assert len(httpx_mock.get_requests()) == 3


def test_max_retry_timeout_validation():
    with pytest.raises(ValueError):
        FakeSettings(max_retry_timeout=0)
    with pytest.raises(ValueError):
        FakeSettings(max_retry_timeout=float("inf"))


async def test_cross_origin_initial_requests_omit_header_and_query_auth(
    httpx_mock, make_client, tmp_path
):
    other_url = "https://other.example/resource"
    same_abs = f"{BASE_URL}/same"
    httpx_mock.add_response(url=f"{BASE_URL}/rel", json={"ok": 1})
    httpx_mock.add_response(url=same_abs, json={"ok": 2})
    httpx_mock.add_response(url=other_url, json={"ok": 3})
    httpx_mock.add_response(url=other_url, content=b"stream-body")
    httpx_mock.add_response(url=other_url, content=b"download-body")

    header_client = make_client(
        auth=HeaderAuth("X-Api-Key", "secret"),
        settings=FakeSettings(max_retries=0),
    )
    try:
        await header_client.request("GET", "rel")
        await header_client.request("GET", same_abs)
        await header_client.request("GET", other_url)
        async with header_client.stream("GET", other_url) as response:
            assert await response.aread() == b"stream-body"
        dest = await header_client.download(other_url, tmp_path / "hdr.bin")
        assert dest.read_bytes() == b"download-body"
    finally:
        await header_client.aclose()

    rel_req, same_req, cross_req, stream_req, dl_req = httpx_mock.get_requests()
    assert rel_req.headers["X-Api-Key"] == "secret"
    assert same_req.headers["X-Api-Key"] == "secret"
    for req in (cross_req, stream_req, dl_req):
        assert "x-api-key" not in req.headers

    httpx_mock.reset()
    httpx_mock.add_response(url=f"{BASE_URL}/rel?api_key=secret", json={"ok": 1})
    httpx_mock.add_response(url=f"{same_abs}?api_key=secret", json={"ok": 2})
    httpx_mock.add_response(url=other_url, json={"ok": 3})
    httpx_mock.add_response(url=other_url, content=b"stream-body")
    httpx_mock.add_response(url=other_url, content=b"download-body")

    query_client = make_client(
        auth=QueryParameterAuth("api_key", "secret"),
        settings=FakeSettings(max_retries=0),
    )
    try:
        await query_client.request("GET", "rel")
        await query_client.request("GET", same_abs)
        await query_client.request("GET", other_url)
        async with query_client.stream("GET", other_url) as response:
            assert await response.aread() == b"stream-body"
        dest = await query_client.download(other_url, tmp_path / "qry.bin")
        assert dest.read_bytes() == b"download-body"
    finally:
        await query_client.aclose()

    q_rel, q_same, q_cross, q_stream, q_dl = httpx_mock.get_requests()
    assert q_rel.url.params.get("api_key") == "secret"
    assert q_same.url.params.get("api_key") == "secret"
    for req in (q_cross, q_stream, q_dl):
        assert "api_key" not in req.url.params


async def test_same_origin_auth_normalizes_default_ports_and_case(
    httpx_mock, make_client
):
    explicit_port = "https://fake.test:443/default-port"
    upper_host = "https://FAKE.TEST:443/upper"
    downgraded = "http://fake.test/downgraded"
    other_port = "https://fake.test:8443/other-port"
    httpx_mock.add_response(url="https://fake.test/default-port", json={"ok": 1})
    httpx_mock.add_response(url="https://fake.test/upper", json={"ok": 2})
    httpx_mock.add_response(url=downgraded, json={"ok": 3})
    httpx_mock.add_response(url=other_port, json={"ok": 4})

    client = make_client(
        auth=HeaderAuth("X-Api-Key", "secret"),
        settings=FakeSettings(max_retries=0),
    )
    try:
        assert client._should_authenticate(httpx.URL("HTTPS://FAKE.TEST:443/path"))
        await client.request("GET", explicit_port)
        await client.request("GET", upper_host)
        await client.request("GET", downgraded)
        await client.request("GET", other_port)
    finally:
        await client.aclose()

    r_port, r_upper, r_http, r_other_port = httpx_mock.get_requests()
    assert r_port.headers["X-Api-Key"] == "secret"
    assert r_upper.headers["X-Api-Key"] == "secret"
    assert "x-api-key" not in r_http.headers
    assert "x-api-key" not in r_other_port.headers


async def test_auth_origins_allows_explicit_secondary_origin(httpx_mock):
    secondary = "https://files.test/archive.zip"
    third_party = "https://third-party.test/public.csv"
    httpx_mock.add_response(url=f"{BASE_URL}/meta", json={"ok": 1})
    httpx_mock.add_response(url=secondary, content=b"zip")
    httpx_mock.add_response(url=third_party, content=b"csv")

    client = BaseApiClient(
        base_url=BASE_URL,
        settings=FakeSettings(max_retries=0),
        unwrapper=FakeUnwrapper(),
        auth=HeaderAuth("Authorization", "Bearer tok"),
        auth_origins=("https://files.test:443",),
    )
    try:
        await client.request("GET", "meta")
        await client.request("GET", secondary)
        await client.request("GET", third_party)
    finally:
        await client.aclose()

    r_base, r_secondary, r_third = httpx_mock.get_requests()
    assert r_base.headers["Authorization"] == "Bearer tok"
    assert r_secondary.headers["Authorization"] == "Bearer tok"
    assert "authorization" not in r_third.headers


async def test_401_after_a_cross_origin_redirect_keeps_the_cached_token(
    httpx_mock, make_client
):
    httpx_mock.add_response(
        url=f"{BASE_URL}/start",
        status_code=302,
        headers={"Location": "https://other.example/private"},
    )
    httpx_mock.add_response(url="https://other.example/private", status_code=401)
    auth = ClientCredentialsAuth("id", "sec", "https://auth.test/token")
    auth._access_token = "cached-token"
    client = make_client(auth=auth, settings=FakeSettings(max_retries=0))
    try:
        with pytest.raises(AuthError):
            await client.request("GET", "start", follow_redirects=True)
    finally:
        await client.aclose()
    assert auth._access_token == "cached-token"
    assert len(httpx_mock.get_requests()) == 2


async def test_cross_origin_401_does_not_invalidate_cached_token(
    httpx_mock, make_client
):
    httpx_mock.add_response(url="https://other.example/private", status_code=401)
    auth = ClientCredentialsAuth("id", "sec", "https://auth.test/token")
    auth._access_token = "cached-token"
    client = make_client(auth=auth, settings=FakeSettings(max_retries=0))
    try:
        with pytest.raises(AuthError):
            await client.request("GET", "https://other.example/private")
    finally:
        await client.aclose()
    assert auth._access_token == "cached-token"
    assert len(httpx_mock.get_requests()) == 1
