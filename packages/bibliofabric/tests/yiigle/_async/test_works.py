"""Offline tests for the Yiigle works resource, driven by pytest-httpx."""

import json

import pytest
from pytest_httpx import HTTPXMock

from bibliofabric.exceptions import APIError, ConfigurationError, ValidationError
from bibliofabric.yiigle import YiigleClient, article_url

from ..conftest import BASE_URL, load_fixture

SEARCH_PATH = "/apiVue/search/searchList"


def posted_body(request) -> dict:
    """Decode the JSON body of one request."""
    return json.loads(request.content.decode("utf-8"))


async def test_search_posts_the_word_query(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(json=load_fixture("search_page.json"))
    page = await client.works.search(query="基层医疗 全科", page_size=4)
    request = httpx_mock.get_requests()[0]
    assert request.method == "POST"
    assert request.url.path == SEARCH_PATH
    assert request.headers["content-type"].startswith("application/json")
    body = posted_body(request)
    assert body == {
        "searchType": "pt",
        "page": 1,
        "pageSize": 4,
        "queryString": "基层医疗 全科",
        "searchText": "基层医疗 全科",
        "isAggregations": "N",
    }
    assert page.total == 1774
    assert len(page.results) == 4
    assert page.results[0].title


async def test_search_reduces_a_boolean_query(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(json=load_fixture("search_page.json"))
    await client.works.search(query="(乡村 OR 农村) AND 医生 NOT 牙科")
    assert posted_body(httpx_mock.get_requests()[0])["queryString"] == "乡村 医生"


async def test_search_translates_a_second_page(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(json=load_fixture("empty.json"))
    await client.works.search(query="全科医学", page=2, page_size=10)
    body = posted_body(httpx_mock.get_requests()[0])
    assert body["page"] == 2
    assert body["pageSize"] == 10


async def test_params_can_override_the_body_keys(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(json=load_fixture("search_page.json"))
    await client.works.search(query="全科医学", params={"searchType": "cb"})
    assert posted_body(httpx_mock.get_requests()[0])["searchType"] == "cb"


async def test_iterate_walks_pages_until_empty(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(json=load_fixture("search_page.json"))
    httpx_mock.add_response(json=load_fixture("empty.json"))
    records = [
        record async for record in client.works.iterate(query="全科医学", page_size=4)
    ]
    assert len(records) == 4
    assert [posted_body(r)["page"] for r in httpx_mock.get_requests()] == [1, 2]


async def test_count_reads_the_total(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(json=load_fixture("search_page.json"))
    assert await client.works.count(query="全科医学") == 1774
    assert posted_body(httpx_mock.get_requests()[0])["pageSize"] == 1


async def test_facets_returns_term_counts(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(json=load_fixture("facets.json"))
    facets = await client.works.facets("全科医学")
    body = posted_body(httpx_mock.get_requests()[0])
    assert body["isAggregations"] == "Y"
    assert body["pageSize"] == 25  # the dialect default, not capped for facets
    assert facets["docType_terms"]["原创论文"] > 0
    assert "infos" not in facets


async def test_a_query_is_required(client):
    with pytest.raises(ConfigurationError, match="needs query="):
        await client.works.search()


async def test_filters_are_rejected(client):
    with pytest.raises(ConfigurationError, match="does not support filters"):
        await client.works.search(query="全科医学", filters={"year": "2024"})


async def test_sort_and_select_are_rejected(client):
    with pytest.raises(ConfigurationError, match="sorting"):
        await client.works.search(query="全科医学", sort="date")
    with pytest.raises(ConfigurationError, match="field selection"):
        await client.works.search(query="全科医学", select=["title"])


async def test_get_is_unsupported(client):
    with pytest.raises(ConfigurationError, match="does not support get"):
        await client.works.get(1692842)


async def test_a_non_200_code_raises_api_error(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(json={"code": 500, "message": "服务器错误", "data": None})
    with pytest.raises(APIError, match="服务器错误"):
        await client.works.search(query="全科医学")


async def test_a_foreign_record_fails_loud(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        json={
            "code": 200,
            "data": {"result": {"searchTotal": 1, "infos": [{"nope": 1}]}},
        }
    )
    with pytest.raises(ValidationError):
        await client.works.search(query="全科医学")


async def test_empty_result_is_a_real_page(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(json=load_fixture("empty.json"))
    page = await client.works.search(query="词组合xyz")
    assert page.results == []
    assert page.total == 0


async def test_client_uses_the_default_base_url(settings):
    async with YiigleClient(settings=settings) as client:
        assert str(client.base_url).rstrip("/") == BASE_URL


def test_article_url():
    assert article_url(1692842) == "https://rs.yiigle.com/cmaid/1692842"
