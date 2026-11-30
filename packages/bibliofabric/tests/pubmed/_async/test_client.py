"""Client-level behavior: auth parameters, contact parameters, headers."""

from bibliofabric import APIError
from bibliofabric.pubmed import PubmedClient, PubmedSettings

from ..conftest import esearch_envelope


async def test_keyless_request_carries_tool_param(httpx_mock, settings):
    httpx_mock.add_response(json=esearch_envelope(["1"]))

    async with PubmedClient(settings=settings) as client:
        await client.ids.search(query="cancer", page_size=1)

    request = httpx_mock.get_requests()[0]
    assert request.url.params["tool"] == "bibliofabric-tests"
    assert "api_key" not in request.url.params


async def test_email_setting_reaches_the_query(httpx_mock):
    httpx_mock.add_response(json=esearch_envelope(["1"]))
    settings = PubmedSettings(
        _env_file=None,
        api_key=None,
        tool="bibliofabric-tests",
        email=" person@example.org ",
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
    )

    async with PubmedClient(settings=settings) as client:
        await client.ids.search(query="cancer", page_size=1)

    assert httpx_mock.get_requests()[0].url.params["email"] == " person@example.org "


async def test_api_key_rides_every_request(httpx_mock, settings):
    httpx_mock.add_response(json=esearch_envelope(["1"]))
    httpx_mock.add_response(
        json={"header": {}, "result": {"uids": ["1"], "1": {"uid": "1"}}}
    )

    async with PubmedClient(settings=settings, api_key="secret123") as client:
        await client.ids.search(query="cancer", page_size=1)
        await client.summaries.by_ids(["1"])

    for request in httpx_mock.get_requests():
        assert request.url.params["api_key"] == "secret123"


async def test_api_key_from_settings_is_used(httpx_mock):
    httpx_mock.add_response(json=esearch_envelope(["1"]))
    settings = PubmedSettings(
        _env_file=None,
        api_key="fromsettings",
        tool=None,
        email=None,
        max_requests_per_second=1_000_000.0,
        max_retries=0,
    )

    async with PubmedClient(settings=settings) as client:
        await client.ids.search(query="cancer", page_size=1)

    assert httpx_mock.get_requests()[0].url.params["api_key"] == "fromsettings"


async def test_error_messages_redact_the_api_key(httpx_mock, settings):
    httpx_mock.add_response(status_code=500, text="boom")

    async with PubmedClient(settings=settings, api_key="secret123") as client:
        try:
            await client.ids.search(query="cancer", page_size=1)
            raise AssertionError("expected APIError")
        except APIError as error:
            assert "secret123" not in str(error)


async def test_settings_defaults_are_keyless_pace():
    settings = PubmedSettings(_env_file=None, api_key=None)
    assert settings.max_requests_per_second == 3.0
    assert settings.max_concurrency == 2
    assert settings.tool == "bibliofabric"


async def test_default_headers_ask_for_json(httpx_mock, settings):
    httpx_mock.add_response(json=esearch_envelope(["1"]))

    async with PubmedClient(settings=settings) as client:
        await client.ids.search(query="cancer", page_size=1)

    assert httpx_mock.get_requests()[0].headers["Accept"] == "application/json"
