"""The ``/ref/instance`` walk: matches beyond the first page and stops."""

import logging

import httpx
import pytest

from bibliofabric import ConfigurationError

from ..conftest import instance_record, search_envelope

FIRST_PAGE = [instance_record(str(i)) for i in range(1, 31)]
SECOND_PAGE = [instance_record(str(i), code=f"portal{i}") for i in range(31, 61)]
LAST_PAGE = [instance_record("61", code="last"), instance_record("62", code="last2")]
ALL_PAGES = [FIRST_PAGE, SECOND_PAGE, LAST_PAGE]


def page_handler(pages: list[list[dict]], num_found: int):
    """Serve ``pages`` by the requested ``start`` offset."""

    def handler(request: httpx.Request) -> httpx.Response:
        start = int(request.url.params.get("start", "0"))
        rows = int(request.url.params.get("rows", "30"))
        index = min(start // rows, len(pages) - 1)
        body = search_envelope(pages[index], num_found=num_found)
        return httpx.Response(200, json=body)

    return handler


async def test_get_finds_an_instance_beyond_the_first_page(httpx_mock, client):
    handler = page_handler(ALL_PAGES, num_found=62)
    for _ in ALL_PAGES:
        httpx_mock.add_callback(handler)
    instance = await client.instances.get("61")
    assert instance.code == "last"
    assert len(httpx_mock.get_requests()) == 3
    assert httpx_mock.get_requests()[-1].url.params["rows"] == "500"
    assert httpx_mock.get_requests()[-1].url.params["start"] == "1000"


async def test_exists_finds_an_instance_beyond_the_first_page(httpx_mock, client):
    handler = page_handler(ALL_PAGES, num_found=62)
    for _ in range(2):
        httpx_mock.add_callback(handler)
    assert await client.instances.exists("35") is True
    assert len(httpx_mock.get_requests()) == 2
    for _ in ALL_PAGES:
        httpx_mock.add_callback(handler)
    assert await client.instances.exists("999") is False


async def test_walk_stops_on_a_repeated_page(httpx_mock, client, caplog):
    def handler(request: httpx.Request) -> httpx.Response:
        body = search_envelope(FIRST_PAGE, num_found=199)
        return httpx.Response(200, json=body)

    httpx_mock.add_callback(handler)
    httpx_mock.add_callback(handler)
    with caplog.at_level(logging.WARNING):
        assert await client.instances.exists("999") is False
    assert len(httpx_mock.get_requests()) == 2
    assert "repeats the previous page" in caplog.text


async def test_blank_instance_id_raises_configuration_error(client):
    with pytest.raises(ConfigurationError):
        await client.instances.get("  ")
    with pytest.raises(ConfigurationError):
        await client.instances.exists("")
