"""Outgoing request shape: paths, params, filter syntax, paging, guards."""

import pytest

from bibliofabric import ConfigurationError, NotFoundError
from bibliofabric.opentextbooklibrary import TextbookFilters

from ..conftest import load_fixture, load_marc, search_page

PAGE = load_fixture("search_page.json")
NOT_FOUND = load_fixture("notfound.json")


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def last_params(httpx_mock) -> dict[str, str]:
    return dict(last_request(httpx_mock).url.params)


def param_list(httpx_mock, name: str) -> list[str]:
    return last_request(httpx_mock).url.params.get_list(name)


async def test_search_uses_json_path_and_query(client, httpx_mock):
    httpx_mock.add_response(json=search_page(PAGE["data"], 2055))
    await client.textbooks.search(query="chemistry")
    request = last_request(httpx_mock)
    assert request.url.path == "/opentextbooks/textbooks.json"
    assert request.headers["accept"] == "application/json"
    assert last_params(httpx_mock) == {"q": "chemistry", "page": "1"}


async def test_search_repeats_array_filters_as_bracket_keys(client, httpx_mock):
    """The API ignores a bare ``licenses=`` parameter, so the client always
    sends the ``licenses[]`` form, repeated per value."""
    httpx_mock.add_response(json=search_page(PAGE["data"], 733))
    await client.textbooks.search(
        TextbookFilters(
            licenses=["Attribution", "Attribution-ShareAlike"], formats="PDF"
        )
    )
    assert param_list(httpx_mock, "licenses[]") == [
        "Attribution",
        "Attribution-ShareAlike",
    ]
    assert param_list(httpx_mock, "formats[]") == ["PDF"]
    assert last_params(httpx_mock).get("licenses") is None


async def test_search_accepts_mapping_filters_and_sort_and_page(client, httpx_mock):
    httpx_mock.add_response(json=search_page(PAGE["data"], 93))
    await client.textbooks.search(
        {"language": "eng", "collection_id": "open-textbook-library"},
        query="chemistry",
        sort="rating",
        page=2,
    )
    assert last_params(httpx_mock) == {
        "language": "eng",
        "collection_id": "open-textbook-library",
        "q": "chemistry",
        "order_by": "rating",
        "page": "2",
    }


async def test_get_uses_json_detail_path(client, httpx_mock):
    detail = load_fixture("textbook_detail.json")
    httpx_mock.add_response(json=detail)
    textbook = await client.textbooks.get(4)
    assert textbook.id == 4
    assert last_request(httpx_mock).url.path == "/opentextbooks/textbooks/4.json"


async def test_get_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(json=NOT_FOUND, status_code=404)
    with pytest.raises(NotFoundError):
        await client.textbooks.get(999999)


async def test_exists_uses_head(client, httpx_mock):
    httpx_mock.add_response(status_code=200)
    assert await client.textbooks.exists(4) is True
    httpx_mock.add_response(json=NOT_FOUND, status_code=404)
    assert await client.textbooks.exists(999999) is False
    assert [r.method for r in httpx_mock.get_requests()] == ["HEAD", "HEAD"]


async def test_by_subject_uses_the_subject_route(client, httpx_mock):
    page = load_fixture("subject_page.json")
    httpx_mock.add_response(json=page)
    result = await client.textbooks.by_subject(18, query="statistics")
    assert result.total == page["links"]["total_count"]
    request = last_request(httpx_mock)
    assert request.url.path == "/opentextbooks/subjects/18.json"
    assert last_params(httpx_mock) == {"q": "statistics", "page": "1"}


async def test_by_subject_rejects_non_integer_ids(client):
    with pytest.raises(ConfigurationError):
        await client.textbooks.by_subject("physics")


async def test_marc_uses_the_marc_route(client, httpx_mock):
    httpx_mock.add_response(
        text=load_marc(), headers={"content-type": "application/marc; charset=utf-8"}
    )
    marc = await client.textbooks.marc(4)
    assert marc.startswith("LEADER")
    assert last_request(httpx_mock).url.path == "/opentextbooks/textbooks/4.marc"


async def test_marc_rejects_non_integer_ids(client):
    with pytest.raises(ConfigurationError):
        await client.textbooks.marc("financial-accounting")


async def test_marc_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(json=NOT_FOUND, status_code=404)
    with pytest.raises(NotFoundError):
        await client.textbooks.marc(999999)


async def test_count_reads_total_count_without_a_second_parameter(client, httpx_mock):
    httpx_mock.add_response(json=search_page([], 532))
    assert await client.textbooks.count() == 532
    assert last_params(httpx_mock) == {"page": "1"}


async def test_page_size_select_and_cursor_raise_before_sending(client, httpx_mock):
    with pytest.raises(ConfigurationError):
        await client.textbooks.search(page_size=5)
    with pytest.raises(ConfigurationError):
        await client.textbooks.search(select=["title"])
    with pytest.raises(ConfigurationError):
        await client.textbooks.search(cursor="x")
    with pytest.raises(ConfigurationError):
        [t async for t in client.textbooks.iterate(page_size=5)]
    with pytest.raises(ConfigurationError):
        await client.textbooks.batch_get(["4"])
    assert httpx_mock.get_requests() == []


async def test_iterate_walks_pages_and_stops_on_the_empty_page(client, httpx_mock):
    first, second = PAGE["data"][:2]
    httpx_mock.add_response(json=search_page([first], 11))
    httpx_mock.add_response(json=search_page([second], 11))
    httpx_mock.add_response(json=search_page([], 11))
    seen = [t.id async for t in client.textbooks.iterate()]
    assert len(seen) == 2
    pages = [r.url.params["page"] for r in httpx_mock.get_requests()]
    assert pages == ["1", "2", "3"]


async def test_iterate_stops_at_total_and_limit(client, httpx_mock):
    first, second = PAGE["data"][:2]
    httpx_mock.add_response(json=search_page([first], 1))
    seen = [t.id async for t in client.textbooks.iterate()]
    assert len(seen) == 1
    assert len(httpx_mock.get_requests()) == 1
    httpx_mock.add_response(json=search_page([first, second], 2055))
    httpx_mock.add_response(json=search_page([second, {**second, "id": 99}], 2055))
    limited = [t.id async for t in client.textbooks.iterate(limit=3)]
    assert len(limited) == 3
