"""Ergonomics regression tests: constructor shortcut, id forms, blocked routes."""

import pytest

from bibliofabric.exceptions import ConfigurationError
from bibliofabric.issn import IssnClient, IssnSettings

from ..conftest import load_json_fixture

RECORD = load_json_fixture("record_print_nature.json")
ISSN = "0028-0836"


def user_agent(request) -> str:
    return request.headers["user-agent"]


async def test_mailto_reaches_the_user_agent(settings, httpx_mock):
    async with IssnClient(settings=settings, mailto="x@example.org") as client:
        httpx_mock.add_response(json=RECORD)
        await client.records.get(ISSN)
        request = httpx_mock.get_requests()[-1]
        assert "x@example.org" in user_agent(request)


async def test_mailto_overrides_the_settings_value(httpx_mock):
    settings = IssnSettings(
        _env_file=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
        mailto="settings@example.org",
    )
    async with IssnClient(settings=settings, mailto="x@example.org") as client:
        httpx_mock.add_response(json=RECORD)
        await client.records.get(ISSN)
        request = httpx_mock.get_requests()[-1]
        assert "x@example.org" in user_agent(request)
        assert "settings@example.org" not in user_agent(request)


async def test_get_accepts_the_printed_word_form(client, httpx_mock):
    httpx_mock.add_response(json=RECORD)
    await client.records.get(f"ISSN {ISSN}")
    request = httpx_mock.get_requests()[-1]
    assert request.url.path == f"/resource/ISSN/{ISSN}"


async def test_blocked_routes_name_the_search_resource(client, httpx_mock):
    blocked = [
        ("search", {}),
        ("iterate", {}),
        ("collect", {}),
        ("first", {}),
        ("count", {}),
    ]
    for name, kwargs in blocked:
        with pytest.raises(ConfigurationError, match="client\\.search\\."):
            await getattr(client.records, name)(**kwargs)
    assert httpx_mock.get_requests() == []


async def test_batch_get_raises_and_sends_no_request(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="batch_get is disabled"):
        await client.records.batch_get([ISSN])
    assert httpx_mock.get_requests() == []
