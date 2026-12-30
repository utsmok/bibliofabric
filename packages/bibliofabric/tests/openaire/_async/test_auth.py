"""Credential wiring: Keycloak client-credentials, refresh token, and anonymous mode."""

import os

import httpx
import pytest

from bibliofabric import ConfigurationError
from bibliofabric.auth import NoAuth, RefreshTokenAuth
from bibliofabric.openaire import OpenAireClient, OpenAireSettings

from .conftest import TOKEN_URL, json_response, load, make_settings, params_of


async def test_anonymous_sends_no_auth_header(httpx_mock, client):
    httpx_mock.add_response(**json_response(load("rp_page.json")))
    await client.research_products.search()
    request = httpx_mock.get_request()
    assert "authorization" not in request.headers


async def test_client_credentials_fetches_bearer_token(httpx_mock):
    httpx_mock.add_response(
        url=TOKEN_URL, json={"access_token": "tok123", "expires_in": 3600}
    )
    httpx_mock.add_response(**json_response(load("rp_page.json")))
    settings = make_settings(client_id="cid", client_secret="secret")
    async with OpenAireClient(settings=settings) as client:
        await client.research_products.search()

    token_request = httpx_mock.get_requests()[0]
    assert token_request.method == "POST"
    assert token_request.url == TOKEN_URL
    assert b"grant_type=client_credentials" in token_request.read()
    assert token_request.headers["authorization"].startswith("Basic ")

    graph_request = httpx_mock.get_requests()[1]
    assert graph_request.headers["authorization"] == "Bearer tok123"


async def test_explicit_auth_strategy_wins(httpx_mock):
    httpx_mock.add_response(**json_response(load("rp_page.json")))
    settings = make_settings(client_id="cid", client_secret="secret")
    async with OpenAireClient(settings=settings, auth_strategy=NoAuth()) as client:
        await client.research_products.search()
    assert len(httpx_mock.get_requests()) == 1
    assert "authorization" not in httpx_mock.get_request().headers


async def test_partial_oauth_credentials_raise_configuration_error():
    with pytest.raises(ConfigurationError, match="client_id"):
        OpenAireClient(settings=make_settings(client_id="only-id"))
    with pytest.raises(ConfigurationError, match="client_secret"):
        OpenAireClient(settings=make_settings(client_secret="only-secret"))
    with pytest.raises(ConfigurationError, match="client_id"):
        OpenAireClient(settings=make_settings(), client_id="kw-only-id")
    with pytest.raises(ConfigurationError, match="client_secret"):
        OpenAireClient(settings=make_settings(), client_secret="kw-only-secret")


async def test_credentials_come_from_environment(monkeypatch):
    monkeypatch.setenv("OPENAIRE_CLIENT_ID", "env-id")
    monkeypatch.setenv("OPENAIRE_CLIENT_SECRET", "env-secret")
    monkeypatch.setenv("OPENAIRE_REFRESH_TOKEN", "env-refresh")
    settings = OpenAireSettings(_env_file=None)
    assert settings.client_id == "env-id"
    assert settings.client_secret is not None
    assert settings.client_secret.get_secret_value() == "env-secret"
    assert settings.refresh_token is not None
    assert settings.refresh_token.get_secret_value() == "env-refresh"
    assert "env-secret" not in repr(settings)
    assert "env-refresh" not in repr(settings)


async def test_refresh_token_auth_wired_and_fetches_bearer_token(httpx_mock):
    httpx_mock.add_response(
        url=TOKEN_URL,
        json={
            "access_token": "rt-access",
            "refresh_token": "rt-next",
            "expires_in": 3600,
        },
    )
    httpx_mock.add_response(**json_response(load("rp_page.json")))
    async with OpenAireClient(
        settings=make_settings(),
        refresh_token="rt-initial",
        client_id="public-client",
    ) as client:
        assert isinstance(client._auth, RefreshTokenAuth)
        await client.research_products.search()

    token_request = httpx_mock.get_requests()[0]
    assert token_request.method == "POST"
    assert token_request.url == TOKEN_URL
    body = token_request.read()
    assert b"grant_type=refresh_token" in body
    assert b"refresh_token=rt-initial" in body
    assert b"client_id=public-client" in body

    graph_request = httpx_mock.get_requests()[1]
    assert graph_request.headers["authorization"] == "Bearer rt-access"


async def test_constructor_kwargs_override_settings(httpx_mock):
    httpx_mock.add_response(
        url=TOKEN_URL, json={"access_token": "kw-tok", "expires_in": 3600}
    )
    httpx_mock.add_response(**json_response(load("rp_page.json")))
    async with httpx.AsyncClient() as injected:
        async with OpenAireClient(
            settings=make_settings(),
            mailto="kw@example.org",
            client_id="kw-id",
            client_secret="kw-secret",
            http_client=injected,
        ) as client:
            await client.research_products.search()
        assert not injected.is_closed
    graph_req = httpx_mock.get_requests()[1]
    assert graph_req.headers["authorization"] == "Bearer kw-tok"
    assert params_of(graph_req)["mailto"] == "kw@example.org"


async def test_aclose_closes_scholix_even_if_graph_close_raises(monkeypatch):
    client = OpenAireClient(settings=make_settings())
    scholix_closed = False
    original_close = client._scholix_api.aclose

    async def boom() -> None:
        raise RuntimeError("graph close failed")

    async def track_scholix_close() -> None:
        nonlocal scholix_closed
        scholix_closed = True
        await original_close()

    monkeypatch.setattr(client._http_client, "aclose", boom)
    monkeypatch.setattr(client._scholix_api, "aclose", track_scholix_close)

    with pytest.raises(RuntimeError, match="graph close failed"):
        await client.aclose()
    assert scholix_closed


async def test_mailto_kwarg_lands_in_user_agent(httpx_mock):
    httpx_mock.add_response(**json_response(load("rp_page.json")))
    async with OpenAireClient(settings=make_settings(), mailto="x@example.org") as c:
        await c.research_products.search()
    user_agent = httpx_mock.get_requests()[-1].headers["user-agent"]
    assert "mailto:x@example.org" in user_agent


def test_anonymous_default_pacing_and_concurrency(monkeypatch):
    for var in (
        "OPENAIRE_CLIENT_ID",
        "OPENAIRE_CLIENT_SECRET",
        "OPENAIRE_REFRESH_TOKEN",
        "OPENAIRE_MAX_REQUESTS_PER_SECOND",
        "OPENAIRE_MAX_CONCURRENCY",
    ):
        monkeypatch.delenv(var, raising=False)
    settings = OpenAireSettings(_env_file=None)
    assert settings.max_requests_per_second == pytest.approx(1.0 / 60.0)
    assert settings.max_concurrency == 1

    client = OpenAireClient(settings=settings)
    assert client.settings.max_requests_per_second == pytest.approx(1.0 / 60.0)
    assert client.settings.max_concurrency == 1


def test_authenticated_default_pacing_and_concurrency(monkeypatch):
    for var in (
        "OPENAIRE_CLIENT_ID",
        "OPENAIRE_CLIENT_SECRET",
        "OPENAIRE_REFRESH_TOKEN",
        "OPENAIRE_MAX_REQUESTS_PER_SECOND",
        "OPENAIRE_MAX_CONCURRENCY",
    ):
        monkeypatch.delenv(var, raising=False)
    cc_settings = OpenAireSettings(
        _env_file=None, client_id="cid", client_secret="secret"
    )
    assert cc_settings.max_requests_per_second == 2.0
    assert cc_settings.max_concurrency == 1

    cc_client = OpenAireClient(settings=cc_settings)
    assert cc_client.settings.max_requests_per_second == 2.0
    assert cc_client.settings.max_concurrency == 1

    rt_client = OpenAireClient(
        settings=OpenAireSettings(_env_file=None), refresh_token="rt-token"
    )
    assert rt_client.settings.max_requests_per_second == 2.0
    assert rt_client.settings.max_concurrency == 1

    # Explicit NoAuth strategy overrides credentials -> anonymous pacing.
    anon_override = OpenAireClient(settings=cc_settings, auth_strategy=NoAuth())
    assert anon_override.settings.max_requests_per_second == pytest.approx(1.0 / 60.0)
    assert anon_override.settings.max_concurrency == 1


def test_explicit_pacing_and_concurrency_overrides_win(monkeypatch):
    for var in (
        "OPENAIRE_CLIENT_ID",
        "OPENAIRE_CLIENT_SECRET",
        "OPENAIRE_REFRESH_TOKEN",
        "OPENAIRE_MAX_REQUESTS_PER_SECOND",
        "OPENAIRE_MAX_CONCURRENCY",
    ):
        monkeypatch.delenv(var, raising=False)
    anon_custom = OpenAireClient(
        settings=OpenAireSettings(
            _env_file=None, max_requests_per_second=0.5, max_concurrency=3
        )
    )
    assert anon_custom.settings.max_requests_per_second == 0.5
    assert anon_custom.settings.max_concurrency == 3

    unthrottled = OpenAireClient(
        settings=OpenAireSettings(_env_file=None, max_requests_per_second=None)
    )
    assert unthrottled.settings.max_requests_per_second is None
    assert unthrottled.settings.max_concurrency == 1

    auth_custom = OpenAireClient(
        settings=OpenAireSettings(
            _env_file=None,
            client_id="cid",
            client_secret="secret",
            max_requests_per_second=0.25,
            max_concurrency=2,
        )
    )
    assert auth_custom.settings.max_requests_per_second == 0.25
    assert auth_custom.settings.max_concurrency == 2


@pytest.fixture
def clean_env(monkeypatch, tmp_path):
    """No ``OPENAIRE_*`` variables and no ``.env`` from the working directory."""
    for name in list(os.environ):
        if name.upper().startswith("OPENAIRE_"):
            monkeypatch.delenv(name)
    monkeypatch.chdir(tmp_path)


def window(client):
    return (client.settings.max_requests_per_window, client.settings.window_seconds)


def test_only_anonymous_graph_requests_get_the_hourly_cap(clean_env):
    anonymous = OpenAireClient()
    assert window(anonymous) == (60, 3600.0)
    assert anonymous.settings.max_concurrency == 1
    assert window(anonymous._scholix_api) == (None, None)

    assert window(OpenAireClient(refresh_token="rt")) == (None, None)
    with_credentials = make_settings(client_id="cid", client_secret="secret")
    assert window(OpenAireClient(settings=with_credentials)) == (None, None)
    # The strategy decides, not the credentials in the settings.
    forced = OpenAireClient(settings=with_credentials, auth_strategy=NoAuth())
    assert window(forced) == (60, 3600.0)


def test_explicit_pacing_replaces_the_anonymous_cap(clean_env):
    paced = OpenAireClient(settings=OpenAireSettings(max_requests_per_second=2.0))
    assert window(paced) == (None, None)
    capped = OpenAireClient(
        settings=OpenAireSettings(max_requests_per_window=10, window_seconds=60)
    )
    assert window(capped) == (10, 60.0)
