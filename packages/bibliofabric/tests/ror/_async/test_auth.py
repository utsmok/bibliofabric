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


async def test_ror_settings_pacing_tiers(monkeypatch):
    monkeypatch.delenv("ROR_CLIENT_ID", raising=False)
    monkeypatch.delenv("ROR_MAX_REQUESTS_PER_SECOND", raising=False)
    monkeypatch.delenv("ROR_MAX_CONCURRENCY", raising=False)

    anon = RorSettings(_env_file=None)
    assert anon.max_requests_per_second == 0.15
    assert anon.max_concurrency == 1
    assert anon.rate_limits == {"zenodo": 0.5}

    blank = RorSettings(_env_file=None, client_id="   ")
    assert blank.max_requests_per_second == 0.15
    assert blank.max_concurrency == 1
    assert blank.rate_limits == {"zenodo": 0.5}

    keyed = RorSettings(_env_file=None, client_id="tok")
    assert keyed.max_requests_per_second == 6.0
    assert keyed.max_concurrency == 5
    assert keyed.rate_limits == {"zenodo": 0.5}


async def test_ror_client_constructor_re_evaluates_pacing_tier(monkeypatch):
    monkeypatch.delenv("ROR_CLIENT_ID", raising=False)
    monkeypatch.delenv("ROR_MAX_REQUESTS_PER_SECOND", raising=False)
    monkeypatch.delenv("ROR_MAX_CONCURRENCY", raising=False)

    async with RorClient(client_id="tok") as keyed:
        assert keyed.settings.max_requests_per_second == 6.0
        assert keyed.settings.max_concurrency == 5
        assert keyed.settings.rate_limits == {"zenodo": 0.5}

    monkeypatch.setenv("ROR_CLIENT_ID", "env-tok")
    async with RorClient(client_id="") as anon:
        assert anon.settings.max_requests_per_second == 0.15
        assert anon.settings.max_concurrency == 1
        assert anon.settings.rate_limits == {"zenodo": 0.5}

    custom = RorSettings(
        _env_file=None,
        client_id=None,
        max_requests_per_second=2.5,
        max_concurrency=2,
        rate_limits={"zenodo": 0.25},
    )
    async with RorClient(settings=custom, client_id="tok") as overridden:
        assert isinstance(overridden.settings, RorSettings)
        assert overridden.settings.client_id == "tok"
        assert overridden.settings.max_requests_per_second == 2.5
        assert overridden.settings.max_concurrency == 2
        assert overridden.settings.rate_limits == {"zenodo": 0.25}
