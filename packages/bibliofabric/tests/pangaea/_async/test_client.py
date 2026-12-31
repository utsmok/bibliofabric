"""The client: hosts, resources, the optional token, and the settings."""

import httpx

from bibliofabric.pangaea import (
    DatasetsResource,
    DatasetsSyncResource,
    MetadataResource,
    MetadataSyncResource,
    PangaeaClient,
    PangaeaSettings,
    PangaeaSyncClient,
)

from ..conftest import OAI, SEARCH, load_fixture

LEAF = load_fixture("jsonld_leaf.json")
LANDING = "https://doi.pangaea.de/10.1594/PANGAEA.962980"


def test_settings_defaults_and_env_prefix(monkeypatch):
    settings = PangaeaSettings(_env_file=None, token=None, mailto=None)
    assert settings.base_url == "https://doi.pangaea.de"
    assert settings.search_url == SEARCH
    assert settings.oai_endpoint == OAI
    assert settings.max_requests_per_second == 2.0
    assert settings.max_concurrency == 5
    monkeypatch.setenv("PANGAEA_MAX_REQUESTS_PER_SECOND", "0.5")
    monkeypatch.setenv("PANGAEA_TOKEN", "t0k")
    from_env = PangaeaSettings(_env_file=None)
    assert from_env.max_requests_per_second == 0.5
    assert from_env.token == "t0k"
    assert "t0k" not in repr(from_env)


def test_urls_can_be_overridden(settings):
    client = PangaeaClient(
        settings=settings,
        base_url="http://landing.test",
        search_url="http://index.test/_search",
        oai_endpoint="http://index.test/oai",
    )
    assert client.base_url == "http://landing.test"
    assert client.search_url == "http://index.test/_search"
    assert client.oai_endpoint == "http://index.test/oai"


async def test_client_keeps_its_resources_and_points_oai_at_the_provider(client):
    assert client.base_url == "https://doi.pangaea.de"
    assert isinstance(client.datasets, DatasetsResource)
    assert isinstance(client.metadata, MetadataResource)
    assert client.datasets is client.datasets
    assert client.metadata is client.metadata
    assert client.oai is client.oai
    assert client.oai._endpoint == OAI


async def test_mailto_lands_in_the_user_agent(httpx_mock):
    settings = PangaeaSettings(
        _env_file=None,
        token=None,
        mailto=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )
    httpx_mock.add_response(json=LEAF, url=LANDING)
    async with PangaeaClient(settings=settings, mailto="me@example.org") as client:
        await client.datasets.get("962980")
    assert "me@example.org" in httpx_mock.get_requests()[-1].headers["user-agent"]


async def test_a_token_is_sent_as_a_bearer_and_nothing_else_is(settings, httpx_mock):
    httpx_mock.add_response(json=LEAF, url=LANDING, is_reusable=True)
    token_settings = PangaeaSettings(
        _env_file=None,
        token="t0k",
        mailto=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )
    async with PangaeaClient(settings=token_settings) as client:
        await client.datasets.get("962980")
    request = httpx_mock.get_requests()[-1]
    assert request.headers["authorization"] == "Bearer t0k"
    async with PangaeaClient(settings=token_settings, token="") as anonymous:
        await anonymous.datasets.get("962980")
    assert "authorization" not in httpx_mock.get_requests()[-1].headers


def test_the_sync_twin_mirrors_the_client(settings):
    with PangaeaSyncClient(settings=settings) as client:
        assert isinstance(client.datasets, DatasetsSyncResource)
        assert isinstance(client.metadata, MetadataSyncResource)
        assert client.search_url == SEARCH
        assert client.oai_endpoint == OAI
        assert type(client).__name__ == "PangaeaSyncClient"


def test_a_caller_owned_http_client_is_reused(settings):
    owned = httpx.AsyncClient()
    client = PangaeaClient(settings=settings, http_client=owned)
    assert client._http_client is owned
    assert client._should_close_client is False


async def test_token_is_sent_to_download_host_but_not_search_or_third_party(
    httpx_mock, tmp_path
):
    download_url = "https://download.pangaea.de/dataset/995426/files/file.zip"
    third_party_url = "https://other.example/file.zip"
    httpx_mock.add_response(json=LEAF, url=LANDING)
    httpx_mock.add_response(content=b"zip", url=download_url)
    httpx_mock.add_response(json={"hits": {"total": 0, "hits": []}}, url=SEARCH)
    httpx_mock.add_response(content=b"other", url=third_party_url)
    token_settings = PangaeaSettings(
        _env_file=None,
        token="t0k",
        mailto=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )
    async with PangaeaClient(settings=token_settings) as client:
        await client.datasets.get("962980")
        await client.download(download_url, tmp_path / "dl.zip")
        await client.metadata.search()
        await client.request("GET", third_party_url)
    r_landing, r_download, r_search, r_third = httpx_mock.get_requests()
    assert r_landing.headers["authorization"] == "Bearer t0k"
    assert r_download.headers["authorization"] == "Bearer t0k"
    assert "authorization" not in r_search.headers
    assert "authorization" not in r_third.headers
