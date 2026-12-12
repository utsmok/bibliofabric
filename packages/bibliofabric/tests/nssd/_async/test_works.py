"""Offline tests for the NSSD works resource, driven by pytest-httpx."""

from urllib.parse import parse_qsl

import pytest
from pytest_httpx import HTTPXMock

from bibliofabric.exceptions import ConfigurationError, ValidationError
from bibliofabric.nssd import NssdClient, WorksResource, article_url

from ..conftest import BASE_URL, load_fixture

SEARCH_URL = f"{BASE_URL}/searchHandler/search"


def posted_form(request) -> dict[str, list[str]]:
    """Decode the ``x-www-form-urlencoded`` body of one request."""
    return dict(parse_qsl(request.content.decode("utf-8")))


async def test_search_posts_the_coded_expression(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(json=load_fixture("search_page.json"))
    page = await client.works.search(query="乡村振兴 AND 数字治理", page_size=3)
    request = httpx_mock.get_requests()[0]
    assert request.method == "POST"
    assert request.url.path == "/searchHandler/search"
    assert request.headers["content-type"] == (
        "application/x-www-form-urlencoded; charset=UTF-8"
    )
    form = posted_form(request)
    assert form["search"] == (
        '(IKTE="乡村振兴" OR IKST="乡村振兴" OR IKSE="乡村振兴") AND '
        '(IKTE="数字治理" OR IKST="数字治理" OR IKSE="数字治理")'
    )
    assert form["pageNum"] == "1"
    assert form["pageSize"] == "3"
    assert page.total == 333
    assert len(page.results) == 3
    assert page.results[0].title


async def test_search_passes_a_hand_written_expression_through(
    client, httpx_mock: HTTPXMock
):
    httpx_mock.add_response(json=load_fixture("search_page.json"))
    expression = '(IKTE="数字治理" OR IKST="数字治理")'
    await client.works.search(query=expression)
    assert posted_form(httpx_mock.get_requests()[0])["search"] == expression


async def test_search_translates_a_second_page(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(json=load_fixture("empty.json"))
    await client.works.search(query="乡村振兴", page=2, page_size=10)
    form = posted_form(httpx_mock.get_requests()[0])
    assert form["pageNum"] == "2"
    assert form["pageSize"] == "10"


async def test_iterate_walks_pages_until_empty(client, httpx_mock: HTTPXMock):
    first = load_fixture("search_page.json")
    second = load_fixture("empty.json")
    httpx_mock.add_response(json=first)
    httpx_mock.add_response(json=second)
    records = [
        record async for record in client.works.iterate(query="数字治理", page_size=3)
    ]
    assert len(records) == 3
    assert [r["pageNum"] for r in map(posted_form, httpx_mock.get_requests())] == [
        "1",
        "2",
    ]


async def test_count_reads_the_total(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(json=load_fixture("search_page.json"))
    assert await client.works.count(query="数字治理") == 333
    assert posted_form(httpx_mock.get_requests()[0])["pageSize"] == "1"


async def test_a_query_is_required(client):
    with pytest.raises(ConfigurationError, match="needs query="):
        await client.works.search()


async def test_filters_are_rejected(client):
    with pytest.raises(ConfigurationError, match="does not support filters"):
        await client.works.search(query="数字治理", filters={"type": "1"})


async def test_sort_and_select_are_rejected(client):
    with pytest.raises(ConfigurationError, match="sorting"):
        await client.works.search(query="数字治理", sort="date")
    with pytest.raises(ConfigurationError, match="field selection"):
        await client.works.search(query="数字治理", select=["title"])


async def test_get_is_unsupported(client):
    with pytest.raises(ConfigurationError, match="does not support get"):
        await client.works.get("XCKJ12022021008")


async def test_batch_is_disabled(client):
    with pytest.raises(ConfigurationError):
        await client.works.batch_get(["XCKJ12022021008"])


async def test_malformed_payload_raises_api_error(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(text="<html>login page</html>")
    with pytest.raises(Exception, match="JSON"):
        await client.works.search(query="数字治理")


async def test_a_foreign_record_fails_loud(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(
        json={"result": True, "code": 200, "data": {"total": 1, "rows": [{"nope": 1}]}}
    )
    with pytest.raises(ValidationError):
        await client.works.search(query="数字治理")


async def test_empty_result_is_a_real_page(client, httpx_mock: HTTPXMock):
    httpx_mock.add_response(json=load_fixture("empty.json"))
    page = await client.works.search(query="不存在的词组合xyz")
    assert page.results == []
    assert page.total == 0


def test_article_url():
    assert article_url("XCKJ12022021008") == (
        "https://www.ncpssd.cn/Literature/articleinfo"
        "?id=XCKJ12022021008&type=journalArticle"
    )


def test_resource_is_reachable_from_the_client(client):
    assert isinstance(client.works, WorksResource)


async def test_client_uses_the_default_base_url(settings):
    async with NssdClient(settings=settings) as client:
        assert str(client.base_url).rstrip("/") == BASE_URL
