"""Optional ``Client-Id`` header: host scoping, overrides, and redaction."""

from typing import Any

from bibliofabric.ror import RorClient, RorDump, RorSettings
from bibliofabric.ror.config import _RorClientIdAuth

from ..conftest import load_fixture

ZENODO_SEARCH = load_fixture("zenodo_search.json")
NEW = ZENODO_SEARCH["hits"]["hits"][0]


def _make_settings(**overrides: Any) -> RorSettings:
    fields: dict[str, Any] = {
        "_env_file": None,
        "client_id": None,
        "max_requests_per_second": 1_000_000.0,
        "max_concurrency": 5,
        "max_retries": 0,
        "max_retry_wait": 0.05,
        "timeout": 5.0,
    }
    fields.update(overrides)
    return RorSettings(**fields)


async def test_client_id_sent_to_ror_api(httpx_mock):
    httpx_mock.add_response(text="OK")
    async with RorClient(settings=_make_settings(client_id="ror-secret-id")) as client:
        assert await client.heartbeat() is True
    request = httpx_mock.get_requests()[-1]
    assert request.url.host == "api.ror.org"
    assert request.headers["client-id"] == "ror-secret-id"


async def test_client_id_not_sent_to_zenodo_dumps_host(httpx_mock, tmp_path):
    httpx_mock.add_response(json=ZENODO_SEARCH)
    httpx_mock.add_response(url="https://zenodo.org/api/records/6347574", json=NEW)
    file_url = NEW["files"][0]["links"]["self"]
    httpx_mock.add_response(url=file_url, content=b"zip-bytes")

    async with RorClient(settings=_make_settings(client_id="ror-secret-id")) as client:
        await client.dumps.releases(limit=1)
        await client.dumps.latest()
        await client.dumps.download(RorDump.model_validate(NEW), tmp_path / "dump.zip")

    requests = httpx_mock.get_requests()
    assert len(requests) == 3
    for request in requests:
        assert request.url.host == "zenodo.org"
        assert "client-id" not in request.headers


async def test_empty_string_client_id_overrides_settings_and_env(
    httpx_mock, monkeypatch
):
    monkeypatch.setenv("ROR_CLIENT_ID", "env-secret-id")
    httpx_mock.add_response(text="OK")
    httpx_mock.add_response(text="OK")

    async with RorClient(settings=_make_settings(client_id="settings-id")) as client:
        assert await client.heartbeat() is True
    assert httpx_mock.get_requests()[-1].headers["client-id"] == "settings-id"

    async with RorClient(
        settings=RorSettings(
            _env_file=None,
            max_requests_per_second=1_000_000.0,
            max_concurrency=5,
            max_retries=0,
            max_retry_wait=0.05,
            timeout=5.0,
        ),
        client_id="",
    ) as client:
        assert await client.heartbeat() is True
    assert "client-id" not in httpx_mock.get_requests()[-1].headers


async def test_client_id_redaction_and_credential_id():
    secret = "super-secret-ror-client-id"
    settings = _make_settings(client_id=secret)
    assert secret not in repr(settings)

    async with (
        RorClient(settings=settings) as client_a,
        RorClient(settings=_make_settings(client_id="other-id")) as client_b,
        RorClient(settings=settings) as client_a_copy,
    ):
        assert "client-id" in client_a._redacted_headers
        sanitized = client_a._sanitize_headers({"Client-Id": secret, "Accept": "*/*"})
        assert sanitized["Client-Id"] != secret
        assert secret not in str(sanitized)
        assert isinstance(client_a._auth, _RorClientIdAuth)
        assert isinstance(client_b._auth, _RorClientIdAuth)
        assert isinstance(client_a_copy._auth, _RorClientIdAuth)
        assert client_a._auth.credential_id() == client_a_copy._auth.credential_id()
        assert client_a._auth.credential_id() != client_b._auth.credential_id()


def test_tier_pacing_follows_client_id_and_preserves_zenodo_limit():
    anon = RorSettings(_env_file=None, client_id=None)
    assert anon.max_requests_per_second is not None
    assert anon.max_requests_per_second <= 50 / 300
    assert anon.max_concurrency == 1
    assert anon.rate_limits["zenodo"] == 0.5

    blank = RorSettings(_env_file=None, client_id="   ")
    assert blank.max_requests_per_second == anon.max_requests_per_second
    assert blank.max_concurrency == 1
    assert blank.rate_limits["zenodo"] == 0.5

    identified = RorSettings(_env_file=None, client_id="test-id")
    assert identified.max_requests_per_second == 6.0
    assert identified.max_concurrency == 5
    assert identified.rate_limits["zenodo"] == 0.5

    explicit = RorSettings(
        _env_file=None,
        client_id="test-id",
        max_requests_per_second=2.0,
        max_concurrency=2,
    )
    assert explicit.max_requests_per_second == 2.0
    assert explicit.max_concurrency == 2
    assert explicit.rate_limits == {}


async def test_client_constructor_client_id_derives_pacing_tier():
    async with RorClient(
        settings=RorSettings(_env_file=None, client_id=None),
        client_id="test-id",
    ) as identified:
        assert identified.settings.max_requests_per_second == 6.0
        assert identified.settings.max_concurrency == 5
        assert identified.settings.rate_limits["zenodo"] == 0.5

    async with RorClient(
        settings=RorSettings(_env_file=None, client_id="test-id"),
        client_id="",
    ) as suppressed:
        assert suppressed.settings.max_requests_per_second is not None
        assert suppressed.settings.max_requests_per_second <= 50 / 300
        assert suppressed.settings.max_concurrency == 1
        assert suppressed.settings.rate_limits["zenodo"] == 0.5
