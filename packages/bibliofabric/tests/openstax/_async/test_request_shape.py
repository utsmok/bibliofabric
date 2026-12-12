"""Outgoing request shape: paths, params, paging, and guards."""

import httpx
import pytest

from bibliofabric import ConfigurationError
from bibliofabric.openstax import BookFilters

from ..conftest import book_detail, books_page


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def last_params(httpx_mock) -> dict[str, str]:
    return dict(last_request(httpx_mock).url.params)


async def test_search_sends_the_page_type_and_paging_params(client, httpx_mock):
    httpx_mock.add_response(json=books_page())
    await client.books.search()
    params = last_params(httpx_mock)
    assert last_request(httpx_mock).url.path.endswith("/pages/")
    assert params["type"] == "books.Book"
    assert params["limit"] == "50"
    assert params["offset"] == "0"


async def test_search_page_sends_the_offset(client, httpx_mock):
    httpx_mock.add_response(json=books_page())
    await client.books.search(page=2, page_size=20)
    params = last_params(httpx_mock)
    assert params["limit"] == "20"
    assert params["offset"] == "20"


async def test_search_clamps_the_page_size_at_200(client, httpx_mock):
    httpx_mock.add_response(json=books_page())
    await client.books.search(page_size=1000)
    assert last_params(httpx_mock)["limit"] == "200"


async def test_search_forwards_query_sort_and_filters(client, httpx_mock):
    httpx_mock.add_response(json=books_page())
    await client.books.search(
        query="chemistry",
        sort="-publish_date",
        filters=BookFilters(book_state="live", is_ap=True),
    )
    params = last_params(httpx_mock)
    assert params["search"] == "chemistry"
    assert params["order"] == "-publish_date"
    assert params["book_state"] == "live"
    assert params["is_ap"] == "true"


async def test_search_selects_fields_as_a_comma_list(client, httpx_mock):
    httpx_mock.add_response(json=books_page())
    await client.books.search(select=["title", "slug"])
    assert last_params(httpx_mock)["fields"] == "title,slug"


async def test_count_reads_meta_total_count(client, httpx_mock):
    httpx_mock.add_response(json={"meta": {"total_count": 130}, "items": []})
    assert await client.books.count() == 130
    assert last_params(httpx_mock)["limit"] == "1"


async def test_get_reads_the_detail_route_by_numeric_id(client, httpx_mock):
    httpx_mock.add_response(json=book_detail())
    book = await client.books.get(873)
    assert last_request(httpx_mock).url.path.endswith("/pages/873/")
    assert "type" not in last_params(httpx_mock)
    assert book.title == "Additive Manufacturing Essentials"


async def test_get_selects_fields_on_the_detail_route(client, httpx_mock):
    httpx_mock.add_response(json=book_detail())
    await client.books.get("873", select=["title"])
    assert last_params(httpx_mock)["fields"] == "title"


async def test_get_rejects_a_slug_as_an_id(client, httpx_mock):
    with pytest.raises(ConfigurationError):
        await client.books.get("chemistry-2e")
    assert httpx_mock.get_requests() == []


async def test_by_slug_filters_the_listing(client, httpx_mock):
    httpx_mock.add_response(json=books_page())
    book = await client.books.by_slug("chemistry-2e")
    assert last_params(httpx_mock)["slug"] == "chemistry-2e"
    assert book is not None and book.id == 873


async def test_by_slug_returns_none_for_a_miss(client, httpx_mock):
    httpx_mock.add_response(json={"meta": {"total_count": 0}, "items": []})
    assert await client.books.by_slug("no-such-book") is None


async def test_batch_get_is_disabled(client):
    with pytest.raises(ConfigurationError):
        await client.books.batch_get(["873"])


async def test_iterate_walks_the_offset_pages(client, httpx_mock):
    httpx_mock.add_response(json=books_page())
    httpx_mock.add_response(json={"meta": {"total_count": 130}, "items": []})
    collected = [book async for book in client.books.iterate(page_size=2)]
    assert len(collected) == 2
    paths = [httpx.Request("GET", str(r.url)).url for r in httpx_mock.get_requests()]
    assert paths[0].params["offset"] == "0"
    assert paths[1].params["offset"] == "2"
