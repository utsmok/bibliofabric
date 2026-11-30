"""Client wiring: resource exposure, credential handling, token lifecycle."""

import pytest
from pydantic import SecretStr

from bibliofabric import AuthError
from bibliofabric.orcid import OrcidClient

from ..conftest import ORCID_ID, load_fixture

RECORD = load_fixture("record.json")
TOKEN_URL = "https://orcid.org/oauth/token"


async def test_client_exposes_resources(settings):
    async with OrcidClient(settings=settings) as client:
        assert client.base_url == "https://pub.orcid.org/v3.0"
        assert client._default_headers == {"Accept": "application/json"}
        assert client.records is client.records
        assert client.person is client.person
        assert client.activities is client.activities
        assert isinstance(client.records._record.suffix, str)
        assert client.records._record.suffix == "record"


@pytest.mark.parametrize(
    "make_client",
    [
        pytest.param(
            lambda settings: OrcidClient(
                settings=settings.model_copy(
                    update={
                        "access_token": SecretStr("held-token"),
                        "client_id": "APP-1",
                        "client_secret": SecretStr("app-secret"),
                    }
                )
            ),
            id="settings",
        ),
        pytest.param(
            lambda settings: OrcidClient(
                settings=settings,
                access_token="held-token",
                client_id="APP-2",
                client_secret="app-secret",
            ),
            id="kwargs",
        ),
    ],
)
async def test_access_token_wins_over_client_credentials(
    httpx_mock, settings, make_client
):
    httpx_mock.add_response(json=RECORD)
    async with make_client(settings) as client:
        await client.records.get(ORCID_ID)
    assert [request.url.host for request in httpx_mock.get_requests()] == [
        "pub.orcid.org"
    ]
    assert httpx_mock.get_requests()[0].headers["authorization"] == "Bearer held-token"


async def test_whitespace_only_credentials_are_treated_as_unset(httpx_mock, settings):
    httpx_mock.add_response(json=RECORD)
    blank = settings.model_copy(
        update={"client_id": "  ", "client_secret": SecretStr("   ")}
    )
    async with OrcidClient(settings=blank) as client:
        await client.records.get(ORCID_ID)
    assert "authorization" not in httpx_mock.get_requests()[0].headers


async def test_whitespace_only_token_falls_back_to_minting(httpx_mock, settings):
    httpx_mock.add_response(
        url=TOKEN_URL,
        method="POST",
        json={
            "access_token": "minted-token",
            "token_type": "bearer",
            "expires_in": 631138518,
            "scope": "/read-public",
        },
    )
    httpx_mock.add_response(json=RECORD)
    minting = settings.model_copy(
        update={
            "access_token": SecretStr("   "),
            "client_id": "APP-1",
            "client_secret": SecretStr("app-secret"),
        }
    )
    async with OrcidClient(settings=minting) as client:
        await client.records.get(ORCID_ID)
    token_request, api_request = httpx_mock.get_requests()
    assert token_request.url == TOKEN_URL
    assert api_request.headers["authorization"] == "Bearer minted-token"


async def test_minted_token_is_refreshed_after_401(httpx_mock, settings):
    for access_token in ("first-token", "second-token"):
        httpx_mock.add_response(
            url=TOKEN_URL,
            method="POST",
            json={
                "access_token": access_token,
                "token_type": "bearer",
                "expires_in": 631138518,
                "scope": "/read-public",
            },
        )
    httpx_mock.add_response(status_code=401)
    httpx_mock.add_response(json=RECORD)
    minting = settings.model_copy(
        update={"client_id": "APP-1", "client_secret": SecretStr("app-secret")}
    )
    async with OrcidClient(settings=minting) as client:
        record = await client.records.get(ORCID_ID)
    assert record.orcid_identifier is not None
    mints = [r for r in httpx_mock.get_requests() if r.url.host == "orcid.org"]
    api_calls = [r for r in httpx_mock.get_requests() if r.url.host == "pub.orcid.org"]
    assert len(mints) == 2
    assert len(api_calls) == 2
    assert api_calls[0].headers["authorization"] == "Bearer first-token"
    assert api_calls[1].headers["authorization"] == "Bearer second-token"


async def test_failed_token_mint_raises_auth_error(httpx_mock, settings):
    httpx_mock.add_response(
        url=TOKEN_URL, method="POST", status_code=400, json={"error": "invalid_client"}
    )
    minting = settings.model_copy(
        update={"client_id": "APP-1", "client_secret": SecretStr("wrong-secret")}
    )
    client = OrcidClient(settings=minting)
    try:
        with pytest.raises(AuthError, match="Failed to fetch access token"):
            await client.records.get(ORCID_ID)
    finally:
        await client.aclose()


async def test_access_token_shortcut_sends_bearer(httpx_mock, settings):
    httpx_mock.add_response(json=RECORD)
    async with OrcidClient(settings=settings, access_token="kwarg-token") as client:
        await client.records.get(ORCID_ID)
    assert httpx_mock.get_requests()[0].headers["authorization"] == "Bearer kwarg-token"


async def test_client_credential_shortcuts_mint_a_token(httpx_mock, settings):
    httpx_mock.add_response(
        url=TOKEN_URL,
        method="POST",
        json={
            "access_token": "minted-token",
            "token_type": "bearer",
            "expires_in": 631138518,
            "scope": "/read-public",
        },
    )
    httpx_mock.add_response(json=RECORD)
    async with OrcidClient(
        settings=settings, client_id="APP-2", client_secret="app-secret"
    ) as client:
        await client.records.get(ORCID_ID)
    hosts = [r.url.host for r in httpx_mock.get_requests()]
    assert hosts == ["orcid.org", "pub.orcid.org"]
    api_request = httpx_mock.get_requests()[1]
    assert api_request.headers["authorization"] == "Bearer minted-token"


async def test_mailto_sets_user_agent(httpx_mock, settings):
    httpx_mock.add_response(json=RECORD)
    async with OrcidClient(settings=settings, mailto="x@example.org") as client:
        await client.records.get(ORCID_ID)
    agent = httpx_mock.get_requests()[0].headers["user-agent"]
    assert "mailto:x@example.org" in agent
