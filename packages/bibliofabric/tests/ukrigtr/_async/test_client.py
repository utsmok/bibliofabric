"""Client-level behaviour: default headers, sole v3 surface, and constructor shortcuts."""

import httpx
import pytest

from bibliofabric.exceptions import APIError, RetiredApiError
from bibliofabric.ukrigtr import UkriGtrClient

from ..conftest import load_fixture

AWARD_ID = "00011bdd-0971-4c62-a83e-38b0d59c57d5"


async def test_requests_send_json_accept_header(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("v3_awards.json"))
    await client.v3.awards.search()
    request = httpx_mock.get_requests()[0]
    assert request.headers["accept"] == "application/json"


async def test_gtr2_attributes_are_removed(client):
    for name in (
        "projects",
        "persons",
        "organisations",
        "funds",
        "outcomes",
        "configs",
    ):
        assert not hasattr(client, name)


async def test_v3_410_keeps_the_generic_api_error(httpx_mock, client):
    httpx_mock.add_response(status_code=410, json={"errorType": "HTTP:GONE"})
    with pytest.raises(APIError) as raised:
        await client.v3.awards.get(AWARD_ID)
    assert not isinstance(raised.value, RetiredApiError)
    assert raised.value.status_code == httpx.codes.GONE


async def test_mailto_reaches_the_user_agent(httpx_mock, settings):
    httpx_mock.add_response(json=load_fixture("v3_awards.json"))
    async with UkriGtrClient(settings=settings, mailto="x@example.org") as client:
        assert await client.v3.awards.count() == 193874
    assert "x@example.org" in httpx_mock.get_requests()[0].headers["user-agent"]


async def test_explicit_mailto_overrides_the_settings_value(httpx_mock, settings):
    httpx_mock.add_response(json=load_fixture("v3_awards.json"))
    from_settings = settings.model_copy(update={"mailto": "settings@example.org"})
    async with UkriGtrClient(settings=from_settings, mailto="kw@example.org") as client:
        await client.v3.awards.count()
    request = httpx_mock.get_requests()[0]
    assert "kw@example.org" in request.headers["user-agent"]
    assert "settings@example.org" not in request.headers["user-agent"]
