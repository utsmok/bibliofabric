"""Outgoing request shape, paging, lookups, and guards."""

from typing import cast

import pytest

from bibliofabric import APIError, ConfigurationError, NotFoundError, OnError

from ..conftest import load_fixture

CLUSTER = load_fixture("cluster.xml")
SRU_FULL = load_fixture("sru_full.xml")
SRU_BRIEF = load_fixture("sru_brief.xml")
SRU_EMPTY = load_fixture("sru_empty.xml")
SRU_NO_TOTAL = (
    '<?xml version="1.0" encoding="UTF-8"?>'
    '<searchRetrieveResponse xmlns="http://www.loc.gov/zing/srw/">'
    "<version>1.1</version><records/>"
    "</searchRetrieveResponse>"
)
EXPLAIN = load_fixture("explain.xml")
AUTOSUGGEST = load_fixture("autosuggest.json")

QUERY = 'local.personalNames all "tolkien"'


def params(request) -> dict[str, str]:
    return dict(request.url.params)


async def test_get_sends_the_bare_id_with_an_xml_accept(client, httpx_mock):
    httpx_mock.add_response(text=CLUSTER)
    cluster = await client.clusters.get("https://viaf.org/viaf/102333412")
    request = httpx_mock.get_requests()[-1]
    assert request.url.path == "/viaf/102333412"
    assert request.headers["accept"] == "application/xml"
    assert cluster.viaf_id == 102333412


async def test_get_404_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(status_code=404, text="Error Code: 404")
    with pytest.raises(NotFoundError):
        await client.clusters.get("99999999999999")


async def test_exists_false_on_404(client, httpx_mock):
    httpx_mock.add_response(status_code=404, text="Error Code: 404")
    assert await client.clusters.exists("99999999999999") is False
    httpx_mock.add_response(text=CLUSTER)
    assert await client.clusters.exists("102333412") is True


async def test_by_lccn_and_by_source_id_build_their_paths(client, httpx_mock):
    httpx_mock.add_response(text=CLUSTER)
    await client.clusters.by_lccn("n79032879")
    assert httpx_mock.get_requests()[-1].url.path == "/viaf/lccn/n79032879"
    httpx_mock.add_response(text=CLUSTER)
    await client.clusters.by_source_id("WKP", "Q36322")
    assert httpx_mock.get_requests()[-1].url.path == "/viaf/sourceID/WKP|Q36322"


async def test_search_sends_cql_and_paging_params(client, httpx_mock):
    httpx_mock.add_response(text=SRU_FULL)
    page = await client.clusters.search(
        query=QUERY, page=2, page_size=3, sort="holdingscount"
    )
    request = httpx_mock.get_requests()[-1]
    assert request.url.path == "/viaf/search"
    assert params(request) == {
        "query": QUERY,
        "maximumRecords": "3",
        "startRecord": "4",
        "sortKey": "holdingscount",
    }
    assert page.total == 93
    assert page.page == 2
    assert page.next_cursor == "3"
    assert len(page.results) == 2
    assert page.meta["record_positions"][0] == 1


async def test_brief_search_declares_the_record_schema(client, httpx_mock):
    httpx_mock.add_response(text=SRU_BRIEF)
    page = await client.brief_clusters.search(query=QUERY, page_size=100)
    assert params(httpx_mock.get_requests()[-1])["recordSchema"] == "BriefVIAF"
    assert params(httpx_mock.get_requests()[-1])["maximumRecords"] == "100"
    assert page.results and page.results[0].headings


async def test_search_rejects_oversized_pages_and_bad_sort(client):
    with pytest.raises(ConfigurationError, match="10"):
        await client.clusters.search(query=QUERY, page_size=11)
    with pytest.raises(ConfigurationError, match="250"):
        await client.brief_clusters.search(query=QUERY, page_size=251)
    with pytest.raises(ConfigurationError, match="holdingscount"):
        await client.clusters.search(query=QUERY, sort="name")


async def test_brief_search_sends_the_server_page_cap(client, httpx_mock):
    httpx_mock.add_response(text=SRU_BRIEF)
    page = await client.brief_clusters.search(query=QUERY, page_size=250)
    assert params(httpx_mock.get_requests()[-1])["maximumRecords"] == "250"
    assert page.results


async def test_empty_answer_gives_an_empty_page(client, httpx_mock):
    httpx_mock.add_response(text=SRU_EMPTY)
    page = await client.clusters.search(query=QUERY)
    assert page.total == 0
    assert page.results == []
    assert page.next_cursor is None


async def test_iterate_walks_the_next_record_position(client, httpx_mock):
    httpx_mock.add_response(text=SRU_BRIEF)
    httpx_mock.add_response(text=SRU_EMPTY)
    hits = [
        hit
        async for hit in client.brief_clusters.iterate(
            query=QUERY, page_size=100, limit=100
        )
    ]
    assert len(hits) == 2
    assert params(httpx_mock.get_requests()[-1])["startRecord"] == "3"


async def test_iterate_budget_requests_a_trimmed_final_page(client, httpx_mock):
    httpx_mock.add_response(text=SRU_BRIEF)
    hits = [hit async for hit in client.brief_clusters.iterate(query=QUERY, limit=1)]
    assert len(hits) == 1
    assert params(httpx_mock.get_requests()[-1])["maximumRecords"] == "1"


async def test_count_asks_for_one_record(client, httpx_mock):
    httpx_mock.add_response(text=SRU_EMPTY)
    assert await client.clusters.count(query=QUERY) == 0
    assert params(httpx_mock.get_requests()[-1])["maximumRecords"] == "1"


async def test_first_returns_none_on_an_empty_answer(client, httpx_mock):
    httpx_mock.add_response(text=SRU_EMPTY)
    assert await client.clusters.first(query=QUERY) is None


async def test_explain_sends_the_operation_parameter(client, httpx_mock):
    httpx_mock.add_response(text=EXPLAIN)
    explain = await client.clusters.explain()
    assert params(httpx_mock.get_requests()[-1])["operation"] == "explain"
    assert explain.num_records == 41_582_598


async def test_suggest_sends_json_accept_and_parses_hits(client, httpx_mock):
    httpx_mock.add_response(text=AUTOSUGGEST)
    hits = await client.suggest.clusters("austen")
    request = httpx_mock.get_requests()[-1]
    assert request.url.path == "/viaf/AutoSuggest"
    assert request.headers["accept"] == "application/json"
    assert params(request)["query"] == "austen"
    assert len(hits) == 3
    assert hits[0].viaf_id == "102333412"
    assert hits[0].source_ids.get("lc") == "n79032879"


async def test_suggest_null_result_is_an_empty_list(client, httpx_mock):
    httpx_mock.add_response(json={"query": "zzqqxwvu", "result": None})
    assert await client.suggest.clusters("zzqqxwvu") == []


async def test_suggest_rejects_an_empty_query(client):
    with pytest.raises(ConfigurationError, match="non-empty"):
        await client.suggest.clusters("  ")


async def test_count_raises_when_the_answer_carries_no_total(client, httpx_mock):
    httpx_mock.add_response(text=SRU_NO_TOTAL)
    with pytest.raises(APIError, match="numberOfRecords"):
        await client.clusters.count(query=QUERY)


async def test_search_rejects_filters_select_and_bad_on_error(client):
    with pytest.raises(ConfigurationError, match="filters"):
        await client.clusters.search(filters={"x": 1}, query=QUERY)
    with pytest.raises(ConfigurationError, match="select"):
        await client.brief_clusters.iterate(query=QUERY, select=["x"])
    on_error = cast(OnError, "maybe")
    with pytest.raises(ConfigurationError, match="on_error"):
        await client.clusters.search(query=QUERY, on_error=on_error)
