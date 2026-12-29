"""The search index: the POST body, paging, the 10,000 window, and errors."""

import copy
import json

import pytest

from bibliofabric import APIError, ConfigurationError
from bibliofabric.pangaea import PANGAEA_DOI_PREFIX

from ..conftest import SEARCH, load_fixture

HITS = load_fixture("search_foraminifera.json")
UNPUBLISHED = load_fixture("search_unpublished.json")
LEXICAL = load_fixture("search_lexical_error.json")
WINDOW = load_fixture("search_window_error.json")


def bodies(httpx_mock) -> list[dict]:

    return [json.loads(request.content) for request in httpx_mock.get_requests()]


def body_of(request) -> dict:

    return json.loads(request.content)


async def test_search_posts_a_lucene_query_and_reads_the_envelope(client, httpx_mock):
    httpx_mock.add_response(json=HITS, url=SEARCH)
    page = await client.metadata.search(query='foraminifera "Mg/Ca"')
    request = httpx_mock.get_requests()[0]
    assert request.method == "POST" and str(request.url) == SEARCH
    assert request.headers["content-type"] == "application/json"
    assert body_of(request) == {
        "query": {"query_string": {"query": 'foraminifera "Mg/Ca"'}},
        "size": 25,
        "from": 0,
        "_source": {"excludes": ["xml"]},
    }
    assert page.total == 15858
    assert len(page) == 3
    assert [hit.doi for hit in page] == [
        f"{PANGAEA_DOI_PREFIX}908097",
        f"{PANGAEA_DOI_PREFIX}910309",
        f"{PANGAEA_DOI_PREFIX}904559",
    ]
    assert page.meta["took"] == 37 and "total_relation" not in page.meta
    assert page.next_cursor is None and page.page == 1


async def test_search_pages_by_window_and_count_asks_for_no_hits(client, httpx_mock):
    httpx_mock.add_response(json=HITS, url=SEARCH, is_reusable=True)
    await client.metadata.search(query="Mg/Ca", page=3, page_size=10)
    assert body_of(httpx_mock.get_requests()[-1])["size"] == 10
    assert body_of(httpx_mock.get_requests()[-1])["from"] == 20
    assert await client.metadata.count(query="Mg/Ca") == 15858
    count_body = body_of(httpx_mock.get_requests()[-1])
    assert count_body["size"] == 0 and count_body["from"] == 0


async def test_search_without_a_query_matches_all_and_extras_pass_through(
    client, httpx_mock
):
    httpx_mock.add_response(json=HITS, url=SEARCH)
    await client.metadata.search(
        params={"sort": [{"agg-pubYear": "desc"}], "_source": False}
    )
    sent = body_of(httpx_mock.get_requests()[-1])
    assert sent["query"] == {"match_all": {}}
    assert sent["sort"] == [{"agg-pubYear": "desc"}]
    assert sent["_source"] is False


async def test_search_stops_at_the_window_before_any_request(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="exceeds the offset window cap"):
        await client.metadata.search(query="Mg/Ca", page=500, page_size=25)
    assert not httpx_mock.get_requests()


async def test_a_window_error_and_a_syntax_error_raise(client, httpx_mock):
    httpx_mock.add_response(
        status_code=500,
        json=WINDOW,
        url=SEARCH,
        headers={"Content-Type": "application/json"},
    )
    with pytest.raises(APIError, match="Result window is too large"):
        await client.metadata.search(params={"from": 10_000, "size": 1})
    httpx_mock.add_response(status_code=400, json=LEXICAL, url=SEARCH)
    with pytest.raises(APIError, match="Failed to parse query"):
        await client.metadata.search(query="foraminifera Mg/Ca")


async def test_iterate_walks_the_window_without_duplicates(client, httpx_mock):

    first = copy.deepcopy(HITS)
    first["hits"]["hits"] = first["hits"]["hits"][:2]
    second = copy.deepcopy(HITS)
    second["hits"]["hits"] = second["hits"]["hits"][2:]
    empty = copy.deepcopy(HITS)
    empty["hits"]["hits"] = []
    for page in (first, second, empty):
        httpx_mock.add_response(json=page, url=SEARCH)
    hits = [hit async for hit in client.metadata.iterate(query="Mg/Ca", page_size=2)]
    assert [hit.id for hit in hits] == [908097, 910309, 904559]
    sent = [body_of(r) for r in httpx_mock.get_requests()]
    assert [b["from"] for b in sent] == [0, 2, 4]
    assert [b["size"] for b in sent] == [2, 2, 2]


async def test_first_collect_and_count(client, httpx_mock):
    httpx_mock.add_response(json=HITS, url=SEARCH, is_reusable=True)
    first = await client.metadata.first(query="Mg/Ca")
    assert first is not None and first.id == 908097
    assert [
        hit.id for hit in await client.metadata.collect(query="Mg/Ca", limit=2)
    ] == [
        908097,
        910309,
    ]


async def test_unpublished_hits_report_their_state(client, httpx_mock):
    httpx_mock.add_response(json=UNPUBLISHED, url=SEARCH)
    page = await client.metadata.search(query="status_num:2")
    assert [hit.status for hit in page] == ["in review", "in review"]
    first = page.results[0]
    assert first.moratorium_until.isoformat() == "2027-06-22"
    assert first.is_restricted and not first.is_published


async def test_a_broken_thumbnail_raises_for_the_whole_page(client, httpx_mock):

    broken = copy.deepcopy(HITS)
    broken["hits"]["hits"][1]["_source"]["xml-thumb"] = "<md:SearchResult>"
    httpx_mock.add_response(json=broken, url=SEARCH)
    with pytest.raises(APIError, match="unreadable xml-thumb"):
        await client.metadata.search(query="Mg/Ca")


async def test_the_index_has_no_route_per_id(client):
    resource = client.metadata
    for name in ("get", "exists", "batch_get"):
        with pytest.raises(ConfigurationError, match=f"does not support {name}\\(\\)"):
            await getattr(resource, name)("962980")
