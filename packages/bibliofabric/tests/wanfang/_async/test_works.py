"""Offline tests for the Wanfang works resource, driven by pytest-httpx."""

import json

import pytest
from pytest_httpx import HTTPXMock

from bibliofabric.exceptions import ConfigurationError, NotFoundError, ValidationError
from bibliofabric.wanfang import (
    WanfangClient,
    WanfangFilter,
    WanfangFilters,
    sort_request,
)

from ..conftest import API_KEY, BASE_URL, load_fixture

QUERY_PATH = "/openwanfang/getQuery"
DOC_PATH = "/openwanfang/getDoc"


def posted_body(request) -> dict:
    """Decode the JSON body of one request."""
    return json.loads(request.content.decode("utf-8"))


def auth_header(request) -> str:
    """Read the auth header of one request."""
    return request.headers["x-app-key"]


async def test_search_posts_the_default_body(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(json=load_fixture("search_live.json"))
    page = await client.works.search(query="数字治理 AND 乡村振兴", page_size=20)
    request = httpx_mock.get_requests()[0]
    assert request.method == "POST"
    assert request.url.path == QUERY_PATH
    assert auth_header(request) == API_KEY
    body = posted_body(request)
    assert body["collections"] == ["OpenPeriodicalChi", "OpenThesis", "OpenConference"]
    assert body["query"] == "数字治理 AND 乡村振兴"
    assert body["start"] == 0
    assert body["rows"] == 20
    assert body["returned_fields"][0] == "Id"
    assert "sort" not in body
    assert page.total == 2104
    assert page.results[0].id == "dbch202004054"
    assert page.results[0].title


async def test_search_translates_select_and_sort(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(json=load_fixture("search_wrapped.json"))
    await client.works.search(
        query="数字治理",
        select=["Id", "Title"],
        sort=["CitedCount:desc", "PublishYear:asc"],
    )
    body = posted_body(httpx_mock.get_requests()[0])
    assert body["returned_fields"] == ["Id", "Title"]
    assert body["sort"] == {
        "sorts": [
            {"by": "CitedCount", "order": "DESC"},
            {"by": "PublishYear", "order": "ASC"},
        ]
    }


async def test_search_defaults_the_sort_order_to_desc(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(json=load_fixture("empty.json"))
    await client.works.search(query="数字治理", sort="PublishYear")
    assert posted_body(httpx_mock.get_requests()[0])["sort"] == {
        "sorts": [{"by": "PublishYear", "order": "DESC"}]
    }


async def test_search_translates_a_second_page(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(json=load_fixture("empty.json"))
    await client.works.search(query="数字治理", page=3, page_size=10)
    body = posted_body(httpx_mock.get_requests()[0])
    assert body["start"] == 20
    assert body["rows"] == 10


async def test_search_maps_a_mapping_filters_object(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(json=load_fixture("empty.json"))
    await client.works.search(
        query="数字治理", filters={"Type": "(Periodical OR Thesis)"}
    )
    assert posted_body(httpx_mock.get_requests()[0])["filters"] == [
        {"field": "Type", "value": "(Periodical OR Thesis)"}
    ]


async def test_search_maps_a_filter_model(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(json=load_fixture("empty.json"))
    filters = WanfangFilters(
        filters=[WanfangFilter(field="Type", value="Periodical", tags=["t1"])]
    )
    await client.works.search(query="数字治理", filters=filters)
    assert posted_body(httpx_mock.get_requests()[0])["filters"] == [
        {"field": "Type", "value": "Periodical", "tags": ["t1"]}
    ]


async def test_params_override_collections(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(json=load_fixture("empty.json"))
    await client.works.search(query="数字治理", params={"collections": ["OpenPatent"]})
    assert posted_body(httpx_mock.get_requests()[0])["collections"] == ["OpenPatent"]


async def test_iterate_walks_offsets_until_empty(client, httpx_mock: HTTPXMock):
    page = load_fixture("search_live.json")
    httpx_mock.add_response(json=page)
    httpx_mock.add_response(json=load_fixture("empty.json"))
    records = [
        record async for record in client.works.iterate(query="数字治理", page_size=2)
    ]
    assert len(records) == 2
    starts = [posted_body(r)["start"] for r in httpx_mock.get_requests()]
    assert starts == [0, 2]


async def test_count_reads_num_found(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(json=load_fixture("search_live.json"))
    assert await client.works.count(query="数字治理") == 2104
    assert posted_body(httpx_mock.get_requests()[0])["rows"] == 1


async def test_the_window_cap_stops_deep_paging(client):
    with pytest.raises(ConfigurationError, match="window"):
        await client.works.search(query="数字治理", page=51, page_size=100)


async def test_get_fetches_the_detail_route(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(json=load_fixture("doc_detail.json"))
    work = await client.works.get("dbch202004054")
    request = httpx_mock.get_requests()[0]
    assert request.method == "POST"
    assert request.url.path == DOC_PATH
    assert posted_body(request) == {
        "collection": "OpenPeriodical",
        "id": "dbch202004054",
        "returned_fields": [
            "Id",
            "Type",
            "Title",
            "Creator",
            "Abstract",
            "Keywords",
            "PublishYear",
            "PeriodicalTitle",
            "MeetingTitle",
            "OriginalOrganization",
            "Degree",
            "DOI",
            "ISSN",
            "Volum",
            "Issue",
            "Page",
            "CitedCount",
            "CorePeriodical",
        ],
    }
    assert work.id == "dbch202004054"
    assert work.title


async def test_get_takes_a_collection_and_select(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(json=load_fixture("doc_detail.json"))
    await client.works.get("Y4059419", collection="OpenThesis", select=["Id", "Title"])
    assert posted_body(httpx_mock.get_requests()[0]) == {
        "collection": "OpenThesis",
        "id": "Y4059419",
        "returned_fields": ["Id", "Title"],
    }


async def test_get_raises_not_found_on_an_empty_answer(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(json={"resource_type": "Periodical", "fields": {}})
    with pytest.raises(NotFoundError):
        await client.works.get("nosuchid")


async def test_batch_get_joins_ids_into_an_id_disjunction(
    client, httpx_mock: HTTPXMock
):
    httpx_mock.add_response(json=load_fixture("search_wrapped.json"))
    result = await client.works.batch_get(["dbch202004054"])
    body = posted_body(httpx_mock.get_requests()[0])
    assert body["query"] == "Id:(dbch202004054)"
    assert result["dbch202004054"].id == "dbch202004054"


async def test_batch_refuses_other_fields(client):
    with pytest.raises(ConfigurationError, match="batches by 'Id' only"):
        await client.works.batch_get(["x"], field="DOI")


async def test_a_foreign_record_fails_loud(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(json={"documents": [{"nope": 1}], "num_found": 1})
    with pytest.raises(ValidationError):
        await client.works.search(query="数字治理")


async def test_sort_request_builds_the_nested_object():
    assert sort_request("CitedCount:desc") == {
        "sorts": [{"by": "CitedCount", "order": "DESC"}]
    }
    assert sort_request("score") == {"sorts": [{"by": "score", "order": "DESC"}]}
    assert sort_request(["score:ASC", "PublishYear"]) == {
        "sorts": [
            {"by": "score", "order": "ASC"},
            {"by": "PublishYear", "order": "DESC"},
        ]
    }
    with pytest.raises(ConfigurationError, match="sort order"):
        sort_request("score:up")


async def test_a_query_is_required(client):
    with pytest.raises(ConfigurationError, match="PQ"):
        await client.works.search()


async def test_client_refuses_to_run_without_a_key(settings):
    with pytest.raises(ValueError, match="AppKey"):
        WanfangClient(settings=settings, api_key="")


async def test_client_uses_the_default_base_url(settings):
    async with WanfangClient(settings=settings, api_key=API_KEY) as client:
        assert str(client.base_url).rstrip("/") == BASE_URL
