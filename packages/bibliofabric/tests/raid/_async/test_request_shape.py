"""Outgoing request shapes of the RAiD client."""

from typing import Any, cast

import pytest

from bibliofabric.exceptions import APIError, ConfigurationError, NotFoundError
from bibliofabric.raid.unwrapper import RaidUnwrapper

from ..conftest import load_fixture, load_object

_CURSOR = "YWZ0ZXI6MTc0Mjk1NTc1NTpodHRwczovL3JhaWQub3JnLzEwLjI2MjU5LzQ4ODc1MQ=="


def last_query(httpx_mock) -> dict[str, str]:
    """Return the query parameters of the last mocked request."""
    return dict(httpx_mock.get_requests()[-1].url.params)


async def test_get_builds_the_handle_path(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("raid.json"))
    raid = await client.raids.get("10.26259/488751")
    assert raid.id == "https://raid.org/10.26259/488751"
    request = httpx_mock.get_requests()[0]
    assert request.method == "GET"
    assert str(request.url) == "https://api.raid.org/raid/10.26259/488751"
    assert request.headers["Accept"] == "application/json"


async def test_get_accepts_the_handle_url(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("raid.json"))
    await client.raids.get("https://raid.org/10.26259/488751/")
    assert str(httpx_mock.get_requests()[0].url) == (
        "https://api.raid.org/raid/10.26259/488751"
    )


async def test_get_rejects_a_non_handle_id_without_a_request(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="handle"):
        await client.raids.get("not-a-raid")
    assert httpx_mock.get_requests() == []


async def test_get_404_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(
        status_code=404,
        json={
            "error": "Not found",
            "message": "No resource at /raid/10.26259/00000000.",
        },
    )
    with pytest.raises(NotFoundError):
        await client.raids.get("10.26259/00000000")


async def test_search_sends_filters_as_query_parameters(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("search_page.json"))
    page = await client.raids.search(
        {"orcid": "0000-0002-1825-0097"}, query="coral", page_size=25
    )
    assert page.results
    params = last_query(httpx_mock)
    assert params["orcid"] == "0000-0002-1825-0097"
    assert params["q"] == "coral"
    assert params["limit"] == "25"


async def test_search_maps_sync_windows_and_cursor(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("search_page.json"))
    await client.raids.search(
        page_size=100,
        cursor=_CURSOR,
        updated_since="2026-11-30T02:47:40.285Z",
        created_since="2026-01-01",
    )
    params = last_query(httpx_mock)
    assert params["limit"] == "100"
    assert params["cursor"] == _CURSOR
    assert params["updatedSince"] == "2026-11-30T02:47:40.285Z"
    assert params["createdSince"] == "2026-01-01"


async def test_search_rejects_two_identifier_filters_without_a_request(
    client, httpx_mock
):
    with pytest.raises(ConfigurationError, match="one identifier filter"):
        await client.raids.search({"orcid": "0000-0002-1825-0097", "doi": "10.5/1"})
    assert httpx_mock.get_requests() == []


async def test_search_rejects_sort_and_select_without_a_request(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="sorting"):
        await client.raids.search(sort="title")
    with pytest.raises(ConfigurationError, match="field selection"):
        await client.raids.search(select=["id"])
    assert httpx_mock.get_requests() == []


async def test_iterate_walks_cursor_pages(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("search_page.json"))
    httpx_mock.add_response(json=load_fixture("search_page2.json"))
    seen = [raid.id async for raid in client.raids.iterate(page_size=100)]
    assert len(seen) == 2
    assert len(set(seen)) == 2
    second = httpx_mock.get_requests()[1]
    assert dict(second.url.params)["cursor"] == _CURSOR


async def test_count_sends_a_minimal_page(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("search_page.json"))
    total = await client.raids.count()
    assert total == load_object("search_page.json")["totalCount"]
    assert last_query(httpx_mock)["limit"] == "1"


async def test_by_prefix_builds_the_prefix_route(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("search_page2.json"))
    raids = await client.raids.by_prefix("10.26259", page_size=100)
    assert len(raids) == 1
    request = httpx_mock.get_requests()[0]
    assert str(request.url).startswith("https://api.raid.org/raid/10.26259/")
    assert dict(request.url.params)["limit"] == "100"


async def test_by_prefix_rejects_a_full_handle(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="bare RAiD handle prefix"):
        await client.raids.by_prefix("10.26259/488751")
    assert httpx_mock.get_requests() == []


async def test_by_prefix_rejects_an_out_of_range_page_size(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="page_size"):
        await client.raids.by_prefix("10.26259", page_size=101)
    assert httpx_mock.get_requests() == []


async def test_service_points_builds_the_directory_route(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("service_points.json"))
    points = await client.service_points.list()
    assert len(points) == 3
    request = httpx_mock.get_requests()[0]
    assert str(request.url) == "https://api.raid.org/service-point/"


async def test_exists_probes_head_and_reads_404(client, httpx_mock):
    httpx_mock.add_response(status_code=404)
    assert await client.raids.exists("10.26259/488751") is False
    assert httpx_mock.get_requests()[0].method == "HEAD"


async def test_updated_since_flows_through_count(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("search_page.json"))
    await client.raids.count(updated_since="1790000000")
    assert last_query(httpx_mock)["updatedSince"] == "1790000000"


async def test_by_prefix_validates_on_error_and_service_points_checks_list(
    client, httpx_mock
):
    with pytest.raises(ConfigurationError):
        await client.raids.by_prefix("10.26259", on_error=cast(Any, "ignore"))

    httpx_mock.add_response(json={"not": "a-list"})
    with pytest.raises(APIError):
        await client.service_points.list()


def test_unwrapper_next_cursor_respects_has_next_page():
    unwrapper = RaidUnwrapper()
    assert (
        unwrapper.next_cursor(
            {"pageInfo": {"hasNextPage": False, "endCursor": "cursor-1"}}
        )
        is None
    )
    assert (
        unwrapper.next_cursor(
            {"pageInfo": {"hasNextPage": True, "endCursor": "cursor-1"}}
        )
        == "cursor-1"
    )


async def test_a_query_over_the_upstream_cap_raises_without_a_request(
    client, httpx_mock
):
    """The 200-character q cap is enforced before the request goes out."""
    with pytest.raises(ConfigurationError, match="200"):
        await client.raids.search(query="x" * 201)
    with pytest.raises(ConfigurationError, match="200"):
        [r async for r in client.raids.iterate(query="x" * 201)]
    assert httpx_mock.get_requests() == []


async def test_first_with_a_sync_window_returns_the_first_raid(client, httpx_mock):
    """`first()` keeps the sync-window overrides of `search()`."""
    httpx_mock.add_response(json=load_fixture("search_page.json"))
    raid = await client.raids.first(updated_since="1790000000")
    assert raid is not None
    assert last_query(httpx_mock)["updatedSince"] == "1790000000"


async def test_first_returns_a_record_from_a_last_page(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("search_page2.json"))
    raid = await client.raids.first(created_since="2026-11-30")
    assert raid is not None
    assert last_query(httpx_mock)["createdSince"] == "2026-11-30"


async def test_first_returns_none_when_nothing_matches(client, httpx_mock):
    httpx_mock.add_response(json={"raids": [], "totalCount": 0, "pageInfo": {}})
    assert await client.raids.first(query="coral") is None
    assert last_query(httpx_mock)["q"] == "coral"
