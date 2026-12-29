"""Outgoing request shape: paths, params, POST bodies, paging, guards."""

import json

import pytest

from bibliofabric import ConfigurationError, NotFoundError

from ..conftest import (
    ARTICLE_ID,
    COLLECTION_ID,
    FILE_ID,
    PROJECT_ID,
    load_fixture,
    slim_article,
)

ARTICLE_PAYLOAD = load_fixture("article")
ARTICLES_PAGE = load_fixture("articles_page")
SEARCH_PAGE = load_fixture("search_page")
VERSIONS_PAGE = load_fixture("versions_page")
FILES_LISTING = load_fixture("files_list")
COLLECTION_PAYLOAD = load_fixture("collection")
COLLECTIONS_PAGE = load_fixture("collections_page")
COLLECTION_VERSIONS_PAGE = load_fixture("collection_versions_page")
PROJECT_PAYLOAD = load_fixture("project")
PROJECTS_PAGE = load_fixture("projects_page")
LICENSES = load_fixture("licenses")
NOT_FOUND = load_fixture("notfound")


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def last_body(httpx_mock) -> dict:
    return json.loads(httpx_mock.get_requests()[-1].read())


async def test_get_sends_bare_id_json_accept_and_user_agent(client, httpx_mock):
    httpx_mock.add_response(json=ARTICLE_PAYLOAD)
    got = await client.articles.get(ARTICLE_ID)
    assert got.id == ARTICLE_ID
    request = last_request(httpx_mock)
    assert request.method == "GET"
    assert request.url.path == f"/v2/articles/{ARTICLE_ID}"
    assert request.headers["accept"] == "application/json"
    assert request.headers["user-agent"].startswith("bibliofabric.figshare/")


async def test_get_accepts_doi_and_url_spellings(client, httpx_mock):
    for value in (
        f"10.6084/m9.figshare.{ARTICLE_ID}",
        f"https://doi.org/10.6084/m9.figshare.{ARTICLE_ID}",
        f"https://figshare.com/articles/dataset/Phoenix/{ARTICLE_ID}",
    ):
        httpx_mock.add_response(json=ARTICLE_PAYLOAD)
        await client.articles.get(value)
    paths = [r.url.path for r in httpx_mock.get_requests()]
    assert paths == [f"/v2/articles/{ARTICLE_ID}"] * 3


async def test_search_posts_flat_body_with_native_ints(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH_PAGE)
    page = await client.articles.search(
        query="climate", filters={"item_type": 3}, page=1, page_size=2
    )
    assert len(page.results) == len(SEARCH_PAGE)
    assert page.total is None
    assert page.next_cursor is None
    request = last_request(httpx_mock)
    assert request.method == "POST"
    assert request.url.path == "/v2/articles/search"
    body = last_body(httpx_mock)
    assert body == {"item_type": 3, "page_size": 2, "page": 1, "search_for": "climate"}


async def test_search_defaults_send_page_and_page_size(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH_PAGE)
    await client.articles.search()
    body = last_body(httpx_mock)
    assert body["page"] == 1
    assert body["page_size"] == 10


async def test_search_sort_splits_order_and_direction(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH_PAGE)
    await client.articles.search(sort="published_date:asc")
    body = last_body(httpx_mock)
    assert body["order"] == "published_date"
    assert body["order_direction"] == "asc"


async def test_search_rejects_unknown_order_before_sending(client, httpx_mock):
    with pytest.raises(ConfigurationError):
        await client.articles.search(sort="bogus_field")
    assert httpx_mock.get_requests() == []


async def test_search_allows_a_three_character_query(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH_PAGE)
    await client.articles.search(query="clx")
    assert last_request(httpx_mock).url.path == "/v2/articles/search"


async def test_page_size_clamps_to_1000(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH_PAGE)
    await client.articles.search(page_size=5000)
    assert last_body(httpx_mock)["page_size"] == 1000


async def test_deep_page_raises_before_sending(client, httpx_mock):
    with pytest.raises(ConfigurationError):
        await client.articles.search(page_size=1000, page=7)
    assert httpx_mock.get_requests() == []


async def test_start_offset_5000_still_sends(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH_PAGE)
    await client.articles.search(page_size=1000, page=6)
    body = last_body(httpx_mock)
    assert body["page"] == 6
    assert body["page_size"] == 1000


async def test_latest_walks_the_get_list(client, httpx_mock):
    httpx_mock.add_response(json=ARTICLES_PAGE)
    page = await client.articles.latest(page_size=2, page=1)
    assert len(page.results) == len(ARTICLES_PAGE)
    request = last_request(httpx_mock)
    assert request.method == "GET"
    assert request.url.path == "/v2/articles"
    assert request.url.params["page_size"] == "2"
    assert request.url.params["page"] == "1"


async def test_latest_sends_order_and_direction(client, httpx_mock):
    httpx_mock.add_response(json=ARTICLES_PAGE)
    await client.articles.latest(sort="published_date:desc")
    params = dict(last_request(httpx_mock).url.params)
    assert params["order"] == "published_date"
    assert params["order_direction"] == "desc"


async def test_versions_lists_version_refs(client, httpx_mock):
    httpx_mock.add_response(json=VERSIONS_PAGE)
    page = await client.articles.versions(ARTICLE_ID)
    assert page.results[0].version == 1
    assert last_request(httpx_mock).url.path == f"/v2/articles/{ARTICLE_ID}/versions"


async def test_version_fetches_the_detail(client, httpx_mock):
    httpx_mock.add_response(json=ARTICLE_PAYLOAD)
    got = await client.articles.version(ARTICLE_ID, 1)
    assert got.version == ARTICLE_PAYLOAD.get("version", 1) or got.id == ARTICLE_ID
    assert last_request(httpx_mock).url.path == f"/v2/articles/{ARTICLE_ID}/versions/1"


async def test_files_and_file_routes(client, httpx_mock):
    httpx_mock.add_response(json=FILES_LISTING)
    files = await client.articles.files(ARTICLE_ID)
    assert files[0].name == FILES_LISTING[0]["name"]
    httpx_mock.add_response(json=FILES_LISTING[0])
    one = await client.articles.file(ARTICLE_ID, FILE_ID)
    assert one.id == FILE_ID
    assert last_request(httpx_mock).url.path == (
        f"/v2/articles/{ARTICLE_ID}/files/{FILE_ID}"
    )


def file_entry(file_id: int) -> dict:
    """One file payload with its own id."""
    return {**FILES_LISTING[0], "id": file_id}


async def test_files_walk_every_page_at_100(client, httpx_mock):
    httpx_mock.add_response(json=[file_entry(number) for number in range(100)])
    httpx_mock.add_response(json=[file_entry(number) for number in range(100, 136)])
    files = await client.articles.files(ARTICLE_ID)
    assert [entry.id for entry in files] == list(range(136))
    assert [dict(request.url.params) for request in httpx_mock.get_requests()] == [
        {"page_size": "100", "page": "1"},
        {"page_size": "100", "page": "2"},
    ]


async def test_files_short_page_ends_after_one_request(client, httpx_mock):
    httpx_mock.add_response(json=FILES_LISTING)
    files = await client.articles.version_files(ARTICLE_ID, 1)
    assert len(files) == 1
    requests = httpx_mock.get_requests()
    assert len(requests) == 1
    assert dict(requests[0].url.params) == {"page_size": "100", "page": "1"}


async def test_version_files_embargo_confidentiality(client, httpx_mock):
    httpx_mock.add_response(json=FILES_LISTING)
    await client.articles.version_files(ARTICLE_ID, 1)
    assert last_request(httpx_mock).url.path == (
        f"/v2/articles/{ARTICLE_ID}/versions/1/files"
    )
    httpx_mock.add_response(json=load_fixture("embargo"))
    embargo = await client.articles.embargo(ARTICLE_ID, 1)
    assert embargo.is_embargoed is False
    httpx_mock.add_response(json=load_fixture("confidentiality"))
    confidentiality = await client.articles.confidentiality(ARTICLE_ID, 1)
    assert confidentiality.is_confidential is False


async def test_download_file_streams_the_target(client, httpx_mock, tmp_path):
    httpx_mock.add_response(
        status_code=302,
        headers={"location": "https://ndownloader.figshare.com/files/1"},
    )
    httpx_mock.add_response(content=b"file-bytes")
    dest = await client.articles.download_file(FILE_ID, tmp_path / "out.bin")
    assert dest.read_bytes() == b"file-bytes"
    paths = [r.url.path for r in httpx_mock.get_requests()]
    assert paths[0] == f"/v2/file/download/{FILE_ID}"
    assert paths[1] == "/files/1"


async def test_count_is_unsupported(client):
    with pytest.raises(ConfigurationError):
        await client.articles.count()
    with pytest.raises(ConfigurationError):
        await client.collections.count()
    with pytest.raises(ConfigurationError):
        await client.projects.count()


async def test_collections_search_and_articles(client, httpx_mock):
    httpx_mock.add_response(json=COLLECTIONS_PAGE)
    page = await client.collections.search(page_size=2)
    assert page.results[0].id == COLLECTIONS_PAGE[0]["id"]
    assert last_request(httpx_mock).url.path == "/v2/collections/search"
    httpx_mock.add_response(json=ARTICLES_PAGE)
    articles = await client.collections.articles(COLLECTION_ID, page_size=2)
    assert len(articles.results) == len(ARTICLES_PAGE)
    assert last_request(httpx_mock).url.path == (
        f"/v2/collections/{COLLECTION_ID}/articles"
    )


async def test_collections_versions_and_version(client, httpx_mock):
    httpx_mock.add_response(json=COLLECTION_VERSIONS_PAGE)
    versions = await client.collections.versions(COLLECTION_ID)
    assert versions.results[0].version == 1
    httpx_mock.add_response(json=COLLECTION_PAYLOAD)
    detail = await client.collections.version(COLLECTION_ID, 1)
    assert detail.id == COLLECTION_ID
    assert last_request(httpx_mock).url.path == (
        f"/v2/collections/{COLLECTION_ID}/versions/1"
    )


async def test_projects_search_get_and_articles(client, httpx_mock):
    httpx_mock.add_response(json=PROJECTS_PAGE)
    page = await client.projects.search(page_size=2)
    assert page.results[0].id == PROJECTS_PAGE[0]["id"]
    assert last_request(httpx_mock).url.path == "/v2/projects/search"
    httpx_mock.add_response(json=PROJECT_PAYLOAD)
    detail = await client.projects.get(PROJECT_ID)
    assert detail.id == PROJECT_ID
    httpx_mock.add_response(json=ARTICLES_PAGE)
    articles = await client.projects.articles(PROJECT_ID)
    assert len(articles.results) == len(ARTICLES_PAGE)
    assert last_request(httpx_mock).url.path == f"/v2/projects/{PROJECT_ID}/articles"


async def test_unpaged_vocabulary_routes_send_no_paging(client, httpx_mock):
    httpx_mock.add_response(json=LICENSES)
    licenses = await client.licenses.search()
    assert len(licenses.results) == len(LICENSES)
    request = last_request(httpx_mock)
    assert request.url.path == "/v2/licenses"
    assert not request.url.params
    with pytest.raises(ConfigurationError):
        await client.licenses.get(1)


async def test_institutions_filter_by_requires_params(client):
    with pytest.raises(ConfigurationError):
        await client.institutions.filter_by("lboro", resource_id="", filename="x")
    with pytest.raises(ConfigurationError):
        await client.institutions.filter_by("lboro", resource_id="r", filename="")


async def test_institutions_filter_by_sends_required_params(client, httpx_mock):
    httpx_mock.add_response(json=[])
    articles = await client.institutions.filter_by(
        "lboro", resource_id="10.1234/r", filename="x.pdf"
    )
    assert articles == []
    request = last_request(httpx_mock)
    assert request.url.path == "/v2/institutions/lboro/articles/filter-by"
    assert request.url.params["resource_id"] == "10.1234/r"
    assert request.url.params["filename"] == "x.pdf"


async def test_not_found_maps_to_notfounderror(client, httpx_mock):
    httpx_mock.add_response(status_code=404, json=NOT_FOUND)
    with pytest.raises(NotFoundError):
        await client.articles.get(999999999999)


async def test_400_surfaces_the_upstream_message(client, httpx_mock):
    httpx_mock.add_response(
        status_code=400,
        json={
            "message": "page_size: 1001 is greater than the maximum of 1000",
            "code": "BadRequest",
        },
    )
    with pytest.raises(Exception, match="page_size"):
        await client.articles.search()


async def test_slim_entries_validate_without_license(client, httpx_mock):
    httpx_mock.add_response(json=[slim_article()])
    page = await client.articles.latest()
    assert page.results[0].license is None


async def test_search_sends_cursor_as_x_cursor_header(client, httpx_mock):
    httpx_mock.add_response(json=[slim_article()], headers={"x-cursor": "token-2"})
    page = await client.articles.search(cursor="token-1")
    request = last_request(httpx_mock)
    assert request.headers["x-cursor"] == "token-1"
    assert "cursor" not in dict(request.url.params)
    assert "page" not in json.loads(request.read())
    assert page.next_cursor == "token-2"


async def test_iterate_pages_past_the_offset_wall_via_x_cursor(client, httpx_mock):
    # The page/offset walk stops at the 5,000-record wall (max_offset); the
    # x-cursor header continues past it. Three mocked pages chain through the
    # header, and the walk ends when the API stops sending it.
    httpx_mock.add_response(
        json=[slim_article(1), slim_article(2)],
        headers={"x-cursor": "token-1"},
    )
    httpx_mock.add_response(
        json=[slim_article(3), slim_article(4)],
        headers={"x-cursor": "token-2"},
    )
    httpx_mock.add_response(json=[slim_article(5)])
    collected = await client.articles.collect(page_size=2)
    assert [entry.id for entry in collected] == [1, 2, 3, 4, 5]
    requests = httpx_mock.get_requests()
    assert len(requests) == 3
    assert "x-cursor" not in requests[0].headers
    assert requests[1].headers["x-cursor"] == "token-1"
    assert requests[2].headers["x-cursor"] == "token-2"
    # Continuation bodies keep page_size and never carry a page key, which is
    # what upstream rejects ("Cursor query context does not match").
    for request in requests[1:]:
        body = json.loads(request.read())
        assert "page" not in body
        assert body["page_size"] == 2


async def test_iterate_stops_when_x_cursor_echoes(client, httpx_mock):
    # An API that answers a cursor request with the same token has no next
    # page, even when the page still carries records.
    httpx_mock.add_response(
        json=[slim_article(1)],
        headers={"x-cursor": "token-1"},
    )
    httpx_mock.add_response(
        json=[slim_article(2)],
        headers={"x-cursor": "token-1"},
    )
    collected = await client.articles.collect(page_size=1)
    assert [entry.id for entry in collected] == [1, 2]
    assert len(httpx_mock.get_requests()) == 2
