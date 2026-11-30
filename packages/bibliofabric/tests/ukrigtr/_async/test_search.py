"""Request shape and response parsing for project search (mocked)."""

import pytest

from bibliofabric import APIError, ConfigurationError, NotFoundError
from bibliofabric.ukrigtr import Project

from ..conftest import PROJECT_ID, envelope, project_record


async def test_search_sends_page_and_size(httpx_mock, client):
    httpx_mock.add_response(json=envelope("project", [project_record()], totalSize=42))
    page = await client.projects.search(page=3, page_size=50)
    request = httpx_mock.get_requests()[0]
    assert request.url.params["p"] == "3"
    assert request.url.params["s"] == "50"
    assert page.total == 42
    assert page.results[0].id == PROJECT_ID


async def test_search_defaults_to_the_upstream_page_size(httpx_mock, client):
    httpx_mock.add_response(json=envelope("project", []))
    await client.projects.search()
    assert httpx_mock.get_requests()[0].url.params["s"] == "20"
    assert httpx_mock.get_requests()[0].url.params["p"] == "1"


async def test_search_page_size_is_capped_at_100(httpx_mock, client):
    httpx_mock.add_response(json=envelope("project", []))
    await client.projects.search(page_size=500)
    assert httpx_mock.get_requests()[0].url.params["s"] == "100"


async def test_search_page_size_below_10_is_sent_as_is(httpx_mock, client):
    """The API rejects sizes under 10 with a 400; the client sends it anyway."""
    httpx_mock.add_response(
        status_code=400,
        json={
            "text": "Invalid request: Page size cannot be less than 10",
            "timestamp": 1,
        },
    )
    with pytest.raises(APIError):
        await client.projects.search(page_size=5)


async def test_first_requests_a_legal_page_size(httpx_mock, client):
    """``first()`` must not send the framework default ``s=1``; the API
    rejects page sizes under 10 with HTTP 400."""
    httpx_mock.add_response(json=envelope("project", [project_record()]))
    first = await client.projects.first(query="graphene")
    assert first.id == PROJECT_ID
    request = httpx_mock.get_requests()[0]
    assert request.url.params["s"] == "10"
    assert request.url.params["p"] == "1"


async def test_batch_get_is_disabled(client):
    """Upstream ignores the ``id`` query parameter, so a batch lookup would
    fetch unrelated records; the client refuses before any request."""
    with pytest.raises(ConfigurationError, match="per id"):
        await client.projects.batch_get([PROJECT_ID])


async def test_search_sends_the_query_as_q(httpx_mock, client):
    httpx_mock.add_response(json=envelope("project", []))
    await client.projects.search(query="graphene")
    assert httpx_mock.get_requests()[0].url.params["q"] == "graphene"


async def test_search_sort_splits_into_sf_and_so(httpx_mock, client):
    httpx_mock.add_response(json=envelope("project", []))
    await client.projects.search(sort="pro.sd desc")
    params = httpx_mock.get_requests()[0].url.params
    assert params["sf"] == "pro.sd"
    assert params["so"] == "D"


async def test_search_sort_without_direction_omits_so(httpx_mock, client):
    httpx_mock.add_response(json=envelope("project", []))
    await client.projects.search(sort="score")
    params = httpx_mock.get_requests()[0].url.params
    assert params["sf"] == "score"
    assert "so" not in params


async def test_search_rejects_unknown_sort_direction(client):
    with pytest.raises(ConfigurationError, match="asc"):
        await client.projects.search(sort="pro.sd sideways")


async def test_search_rejects_malformed_sort(client):
    with pytest.raises(ConfigurationError, match="field code"):
        await client.projects.search(sort="pro.sd desc extra")


async def test_search_meta_carries_the_paging_fields(httpx_mock, client):
    httpx_mock.add_response(
        json=envelope("project", [], page=2, size=10, totalPages=15, totalSize=150)
    )
    page = await client.projects.search(page=2, page_size=10)
    assert page.meta["page"] == 2
    assert page.meta["totalPages"] == 15


async def test_count_requests_the_minimum_page_size(httpx_mock, client):
    httpx_mock.add_response(json=envelope("project", [], totalSize=158710))
    assert await client.projects.count() == 158710
    assert httpx_mock.get_requests()[0].url.params["s"] == "10"


async def test_iterate_stops_at_the_total(httpx_mock, client):
    records = [project_record(record_id=f"ID-{n}") for n in range(3)]
    httpx_mock.add_response(json=envelope("project", records, totalSize=3))
    collected = [record.id async for record in client.projects.iterate(page_size=2)]
    assert collected == ["ID-0", "ID-1", "ID-2"]
    assert len(httpx_mock.get_requests()) == 1


async def test_iterate_walks_pages(httpx_mock, client):
    httpx_mock.add_response(
        json=envelope("project", [project_record()], totalSize=2, totalPages=2)
    )
    httpx_mock.add_response(
        json=envelope("project", [project_record()], totalSize=2, totalPages=2)
    )
    collected = [record.id async for record in client.projects.iterate(page_size=1)]
    assert len(collected) == 2
    assert len(httpx_mock.get_requests()) == 2


async def test_get_fetches_the_record_route(httpx_mock, client):
    httpx_mock.add_response(json=project_record())
    project = await client.projects.get(PROJECT_ID)
    assert isinstance(project, Project)
    assert project.title == "Building Banter"
    request = httpx_mock.get_requests()[0]
    assert request.url.path == f"/gtr/api/projects/{PROJECT_ID}"
    assert "s" not in request.url.params


async def test_get_unknown_id_raises_not_found(httpx_mock, client):
    httpx_mock.add_response(
        status_code=404,
        json={
            "text": "Unable to find projects with id: nope",
            "timestamp": 1796055428265,
        },
    )
    with pytest.raises(NotFoundError):
        await client.projects.get("nope")


async def test_page_beyond_the_last_raises_not_found(httpx_mock, client):
    httpx_mock.add_response(status_code=404, json={"text": "Not Found", "timestamp": 1})
    with pytest.raises(NotFoundError):
        await client.projects.search(page=99_999)
