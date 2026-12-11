"""The CSV ``/object_ids`` route: params, parsing, and the id walk."""

from pathlib import Path

import pytest

from bibliofabric import ConfigurationError

FIXTURES = Path(__file__).parent.parent / "fixtures"

PAGE_ONE = (FIXTURES / "ids_page.csv").read_text()
PAGE_TWO = "59,2023-02-22 11:23:55\n"
EXHAUSTED = ""


async def test_entries_parse_the_csv_page(client, httpx_mock):
    httpx_mock.add_response(
        content=PAGE_ONE.encode(), headers={"content-type": "text/csv"}
    )
    entries = await client.object_ids.entries("publication")
    assert [(entry.id, entry.date_modified.year) for entry in entries] == [
        (2, 2025),
        (3, 2026),
        (4, 2023),
        (6, 2025),
        (7, 2026),
    ]


async def test_entries_send_item_type_and_paging(client, httpx_mock):
    httpx_mock.add_response(content=PAGE_ONE.encode())
    await client.object_ids.entries("funder", limit=10, offset=20, search_after="57")
    params = httpx_mock.get_requests()[-1].url.params
    assert params["item-type"] == "funder"
    assert params["limit"] == "10"
    assert params["offset"] == "20"
    assert params["search_after"] == "57"


async def test_entries_send_the_effective_default_limit(client, httpx_mock):
    """The offset window is checked against the limit the route serves."""
    httpx_mock.add_response(content=PAGE_ONE.encode())
    await client.object_ids.entries("repository")
    params = httpx_mock.get_requests()[-1].url.params
    assert params["limit"] == "5000"
    assert params["item-type"] == "repository"


async def test_invalid_item_type_is_rejected_before_the_request(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="item-type"):
        await client.object_ids.entries("journal")
    with pytest.raises(ConfigurationError, match="limit"):
        await client.object_ids.entries("funder", limit=6000)
    with pytest.raises(ConfigurationError, match="Position paging"):
        await client.object_ids.entries("funder", limit=5000, offset=2)
    assert httpx_mock.get_requests() == []


async def test_iterate_walks_by_the_last_id(client, httpx_mock):
    httpx_mock.add_response(content=PAGE_ONE.encode())
    httpx_mock.add_response(content=PAGE_TWO.encode())
    httpx_mock.add_response(content=EXHAUSTED.encode())
    ids = [entry.id async for entry in client.object_ids.iterate("publisher")]
    assert ids == [2, 3, 4, 6, 7, 59]
    assert httpx_mock.get_requests()[-1].url.params["search_after"] == "59"


async def test_iterate_stops_after_a_short_page(client, httpx_mock):
    httpx_mock.add_response(content=PAGE_TWO.encode())
    ids = [entry.id async for entry in client.object_ids.iterate("funder", limit=2)]
    assert ids == [59]
    assert len(httpx_mock.get_requests()) == 1


async def test_csv_fixture_rows_match_the_documentation_example(client, httpx_mock):
    httpx_mock.add_response(content=PAGE_ONE.encode())
    entries = await client.object_ids.entries("funder")
    assert entries[0].date_modified.strftime("%Y-%m-%d %H:%M:%S") == (
        "2025-10-27 11:31:34"
    )
