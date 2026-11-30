"""Credentials: client-credentials flow (mocked), anonymous default, guards."""

import pytest
from pydantic import SecretStr

from bibliofabric.auth import ClientCredentialsAuth, NoAuth
from bibliofabric.dryad import DryadClient, DryadSettings
from bibliofabric.exceptions import AuthError, ConfigurationError

from ..conftest import TOKEN_URL, load_fixture

DATASET = load_fixture("dataset.json")
UNAUTHORIZED = load_fixture("unauthorized.json")


def client_with(settings, **kwargs):
    return DryadClient(settings=settings, **kwargs)


async def test_anonymous_by_default(settings):
    async with client_with(settings) as client:
        assert isinstance(client._auth, NoAuth)


async def test_incomplete_credentials_raise(settings):
    with pytest.raises(ConfigurationError):
        client_with(settings, client_id="only-the-id")
    blank = settings.model_copy(update={"client_id": "id", "client_secret": None})
    with pytest.raises(ConfigurationError):
        client_with(blank)


def test_settings_are_explicit_and_secret_is_masked(settings):
    assert settings.client_id is None
    assert settings.client_secret is None
    with_secret = settings.model_copy(
        update={"client_id": "app-1", "client_secret": "very-secret"}
    )
    assert "very-secret" not in repr(with_secret)


async def test_client_credentials_mint_a_token_and_bearer_is_sent(settings, httpx_mock):
    httpx_mock.add_response(
        url=TOKEN_URL,
        method="POST",
        json={"access_token": "minted", "token_type": "bearer", "expires_in": 3600},
    )
    httpx_mock.add_response(json=DATASET)
    creds = settings.model_copy(
        update={
            "client_id": "app-1",
            "client_secret": SecretStr("app-secret"),
        }
    )
    async with client_with(creds) as client:
        assert isinstance(client._auth, ClientCredentialsAuth)
        await client.datasets.get("doi:10.5061/dryad.7rh4625")
    token_requests = [
        r
        for r in httpx_mock.get_requests()
        if r.url.host == "datadryad.org" and str(r.url.path).endswith("/oauth/token")
    ]
    assert len(token_requests) == 1
    body = token_requests[0].read().decode()
    assert "grant_type=client_credentials" in body
    assert httpx_mock.get_requests()[-1].headers["authorization"] == "Bearer minted"


async def test_download_requires_token_and_401_raises(settings, httpx_mock, tmp_path):
    httpx_mock.add_response(json=UNAUTHORIZED, status_code=401)
    async with client_with(settings) as client:
        with pytest.raises(AuthError):
            await client.files.download(1, tmp_path / "f.bin")
    assert httpx_mock.get_requests()[0].method == "GET"


async def test_env_prefix_is_dryad(monkeypatch):
    monkeypatch.setenv("DRYAD_CLIENT_ID", "env-id")
    got = DryadSettings(_env_file=None)
    assert got.client_id == "env-id"
    monkeypatch.delenv("DRYAD_CLIENT_ID")
