"""The ``x-api-key`` header and its redaction."""

import json

import pytest

from bibliofabric import AuthError
from bibliofabric.openpolicyfinder import (
    OpenPolicyFinderClient,
    OpenPolicyFinderSettings,
)

from ..conftest import KEY, funder, retrieve_page

KEYED_SETTINGS = OpenPolicyFinderSettings(
    _env_file=None,
    api_key="settings-key",
    mailto=None,
    user_agent=None,
    max_requests_per_second=1_000_000.0,
    max_concurrency=5,
    max_retries=0,
    max_retry_wait=0.05,
    timeout=5.0,
)


async def test_key_setting_is_sent_as_x_api_key(httpx_mock):
    httpx_mock.add_response(json=retrieve_page([funder()]))
    async with OpenPolicyFinderClient(settings=KEYED_SETTINGS) as client:
        await client.funders.search()
    request = httpx_mock.get_requests()[-1]
    assert request.headers["x-api-key"] == "settings-key"


async def test_api_key_kwarg_overrides_settings(settings, httpx_mock):
    httpx_mock.add_response(json=retrieve_page([funder()]))
    async with OpenPolicyFinderClient(settings=settings, api_key=KEY) as client:
        await client.funders.search()
    request = httpx_mock.get_requests()[-1]
    assert request.headers["x-api-key"] == KEY


async def test_empty_api_key_kwarg_forces_anonymous_access(httpx_mock):
    httpx_mock.add_response(json=retrieve_page([funder()]))
    async with OpenPolicyFinderClient(settings=KEYED_SETTINGS, api_key="") as client:
        await client.funders.search()
    request = httpx_mock.get_requests()[-1]
    assert "x-api-key" not in request.headers


async def test_without_a_key_the_client_sends_no_header(settings, httpx_mock):
    httpx_mock.add_response(json=retrieve_page([funder()]))
    async with OpenPolicyFinderClient(settings=settings) as client:
        await client.funders.search()
    request = httpx_mock.get_requests()[-1]
    assert "x-api-key" not in request.headers


async def test_auth_error_strings_do_not_leak_the_key(settings, httpx_mock):
    httpx_mock.add_response(
        status_code=403, json={"error": "Missing Authentication Token"}
    )
    async with OpenPolicyFinderClient(
        settings=settings, api_key="secret-do-not-leak"
    ) as client:
        with pytest.raises(AuthError) as raised:
            await client.funders.search()
    assert "secret-do-not-leak" not in str(raised.value)
    assert raised.value.body == {"error": "Missing Authentication Token"}


async def test_gateway_rejection_body_is_attached(settings, httpx_mock):
    httpx_mock.add_response(
        status_code=403, json={"message": "Missing Authentication Token"}
    )
    async with OpenPolicyFinderClient(settings=settings, api_key=KEY) as client:
        with pytest.raises(AuthError) as raised:
            await client.funders.search()
    assert raised.value.status_code == 403
    assert "Missing Authentication Token" in json.dumps(raised.value.body)
