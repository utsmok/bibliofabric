"""Client-level behaviour: default headers and constructor shortcuts."""

import httpx
import pytest

from bibliofabric.exceptions import APIError, RetiredApiError
from bibliofabric.ukrigtr import UkriGtrClient

from ..conftest import PROJECT_ID, envelope, project_record


async def test_requests_send_the_json_v7_accept_header(httpx_mock, client):
    httpx_mock.add_response(json=envelope("project", [project_record()]))
    await client.projects.get(PROJECT_ID)
    request = httpx_mock.get_requests()[0]
    assert request.headers["accept"] == "application/vnd.rcuk.gtr.json-v7"


async def test_gtr2_410_raises_the_retired_api_error(httpx_mock, client):
    httpx_mock.add_response(
        status_code=410,
        json={
            "status": 410,
            "message": "This Gateway to Research API has been retired and "
            "replaced by the new Gateway to Research API.",
        },
    )
    with pytest.raises(RetiredApiError) as raised:
        await client.projects.get(PROJECT_ID)
    assert "client.v3" in str(raised.value)


async def test_v3_410_keeps_the_generic_api_error(httpx_mock, client):
    httpx_mock.add_response(status_code=410, json={"errorType": "HTTP:GONE"})
    with pytest.raises(APIError) as raised:
        await client.v3.awards.get(PROJECT_ID)
    assert not isinstance(raised.value, RetiredApiError)
    assert raised.value.status_code == httpx.codes.GONE


async def test_mailto_reaches_the_user_agent(httpx_mock, settings):
    httpx_mock.add_response(json=envelope("project", [], totalSize=7))
    async with UkriGtrClient(settings=settings, mailto="x@example.org") as client:
        assert await client.projects.count() == 7
    assert "x@example.org" in httpx_mock.get_requests()[0].headers["user-agent"]


async def test_explicit_mailto_overrides_the_settings_value(httpx_mock, settings):
    httpx_mock.add_response(json=envelope("project", [], totalSize=7))
    from_settings = settings.model_copy(update={"mailto": "settings@example.org"})
    async with UkriGtrClient(settings=from_settings, mailto="kw@example.org") as client:
        await client.projects.count()
    request = httpx_mock.get_requests()[0]
    assert "kw@example.org" in request.headers["user-agent"]
    assert "settings@example.org" not in request.headers["user-agent"]
