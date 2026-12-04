"""Outgoing request shape: paths, params, id normalization, paging, guards."""

import httpx
import pytest

from bibliofabric import ConfigurationError, NotFoundError
from bibliofabric.openlibrary import (
    AuthorFilters,
    WorkFilters,
)

from ..conftest import entries_page, load_fixture, search_works_page

WORK = load_fixture("work.json")
EDITION = load_fixture("edition.json")
AUTHOR = load_fixture("author.json")
SUBJECT = load_fixture("subject.json")


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def last_params(httpx_mock) -> dict[str, str]:
    return dict(last_request(httpx_mock).url.params)


async def test_get_accepts_the_three_id_forms(client, httpx_mock):
    """Open Library answers the bare OLID, the record path, and the full URL."""
    httpx_mock.add_response(json=WORK)
    await client.works.get("/works/OL45804W")
    httpx_mock.add_response(json=WORK)
    await client.works.get("https://openlibrary.org/works/OL45804W")
    httpx_mock.add_response(json=WORK)
    await client.works.get("OL45804W")
    assert [r.url.path for r in httpx_mock.get_requests()] == [
        "/works/OL45804W.json",
        "/works/OL45804W.json",
        "/works/OL45804W.json",
    ]


async def test_get_sends_accept_json(client, httpx_mock):
    httpx_mock.add_response(json=WORK)
    record = await client.works.get("OL45804W")
    assert record.key == WORK["key"]
    request = last_request(httpx_mock)
    assert request.headers["accept"] == "application/json"


async def test_get_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(
        json={"error": "notfound", "key": "/works/OL9999999999X"}, status_code=404
    )
    with pytest.raises(NotFoundError):
        await client.works.get("OL9999999999X")


async def test_editions_get_reads_books_route(client, httpx_mock):
    httpx_mock.add_response(json=EDITION)
    record = await client.editions.get("OL37509862M")
    assert record.key == EDITION["key"]
    assert last_request(httpx_mock).url.path == "/books/OL37509862M.json"


async def test_editions_search_is_unsupported(client):
    with pytest.raises(ConfigurationError):
        await client.editions.search()


async def test_books_get_normalizes_isbn(client, httpx_mock):
    """ISBN-10 in any hyphenation becomes the compact ISBN-13 in the path."""
    httpx_mock.add_response(json=EDITION)
    record = await client.books.get("978-0-451-52493-5")
    assert record.key == EDITION["key"]
    assert last_request(httpx_mock).url.path == "/isbn/9780451524935.json"


async def test_books_get_follows_the_isbn_redirect(client, httpx_mock):
    """The ISBN route redirects to the edition record."""
    httpx_mock.add_response(
        status_code=302,
        headers={"Location": f"{client.base_url}/books/OL37509862M.json"},
    )
    httpx_mock.add_response(json=EDITION)
    record = await client.books.get("9780451524935")
    assert record.key == EDITION["key"]
    assert [r.url.path for r in httpx_mock.get_requests()] == [
        "/isbn/9780451524935.json",
        "/books/OL37509862M.json",
    ]


async def test_subject_get_builds_the_slug(client, httpx_mock):
    httpx_mock.add_response(json=SUBJECT)
    subject = await client.subjects.get("science fiction")
    assert subject.name == SUBJECT["name"]
    assert last_request(httpx_mock).url.path == "/subjects/science_fiction.json"


async def test_works_search_sends_q_page_limit_and_filters(client, httpx_mock):
    httpx_mock.add_response(json=search_works_page())
    page = await client.works.search(
        WorkFilters(
            title="hobbit",
            author="tolkien",
            publish_year="[2000 TO 2005]",
            has_fulltext=True,
        ),
        query="bilbo",
        page=2,
        page_size=5,
    )
    assert page.total == search_works_page()["numFound"]
    assert page.page == 2
    assert last_request(httpx_mock).url.path == "/search.json"
    params = last_params(httpx_mock)
    assert params["q"] == "bilbo"
    assert params["page"] == "2"
    assert params["limit"] == "5"
    assert params["title"] == "hobbit"
    assert params["author"] == "tolkien"
    assert params["publish_year"] == "[2000 TO 2005]"
    assert params["has_fulltext"] == "true"


async def test_authors_search_sends_its_route(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("search_authors.json"))
    page = await client.authors.search(AuthorFilters(q="ursula le guin"))
    assert page.total == 3
    assert last_request(httpx_mock).url.path == "/search/authors.json"
    assert last_params(httpx_mock)["q"] == "ursula le guin"


async def test_subjects_search_sends_its_route(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("search_subjects.json"))
    page = await client.subjects.search(query="science fiction")
    assert page.total == 810
    assert last_request(httpx_mock).url.path == "/search/subjects.json"


async def test_count_uses_one_record_page(client, httpx_mock):
    httpx_mock.add_response(json=search_works_page())
    total = await client.works.count(query="hobbit")
    assert total == search_works_page()["numFound"]
    assert last_params(httpx_mock) == {"q": "hobbit", "page": "1", "limit": "1"}


async def test_work_editions_pages_the_entries_route(client, httpx_mock):
    httpx_mock.add_response(json=entries_page())
    page = await client.works.editions("OL45804W", page=1, page_size=2)
    assert page.total == entries_page()["size"]
    assert [edition.key for edition in page.results]
    assert last_request(httpx_mock).url.path == "/works/OL45804W/editions.json"
    assert last_params(httpx_mock) == {"page": "1", "limit": "2"}


async def test_author_works_pages_the_entries_route(client, httpx_mock):
    httpx_mock.add_response(json=entries_page())
    page = await client.authors.works("OL31353A", page=2, page_size=3)
    assert page.total == entries_page()["size"]
    assert last_request(httpx_mock).url.path == "/authors/OL31353A/works.json"
    assert last_params(httpx_mock) == {"page": "2", "limit": "3"}


async def test_iterate_walks_two_pages(client, httpx_mock):
    first = search_works_page()
    second = search_works_page()
    second["docs"] = []
    httpx_mock.add_response(json=first)
    httpx_mock.add_response(json=second)
    keys = [
        record.key async for record in client.works.iterate(query="hobbit", page_size=3)
    ]
    assert keys == [record["key"] for record in first["docs"]]
    assert [dict(r.url.params)["page"] for r in httpx_mock.get_requests()] == [
        "1",
        "2",
    ]


def test_rate_class_routes_covers_to_its_own_class(client):
    request = httpx.Request("GET", "https://covers.openlibrary.org/b/id/1-M.jpg")
    assert client._rate_class(request) == "covers"
    request = httpx.Request("GET", f"{client.base_url}/search.json")
    assert client._rate_class(request) == "default"
