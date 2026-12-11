"""Outgoing request shape: paths, params, sort and filter grammar, bodies."""

import json
from urllib.parse import quote

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.nasads import RecordFilters

from ..conftest import doc, load_fixture, search_envelope

SEARCH = load_fixture("search_page.json")


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def last_params(httpx_mock) -> dict[str, list[str]]:
    """Map the query parameters of the last request, lists for repeats."""
    grouped: dict[str, list[str]] = {}
    for key, value in last_request(httpx_mock).url.params.multi_items():
        grouped.setdefault(key, []).append(value)
    return grouped


async def test_search_sends_solr_params(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH)
    await client.records.search(
        query="black holes",
        select=["bibcode", "title"],
        page_size=25,
        sort="date:desc",
    )
    request = last_request(httpx_mock)
    assert last_params(httpx_mock) == {
        "q": ["black holes"],
        "fl": ["bibcode,title"],
        "rows": ["25"],
        "start": ["0"],
        "sort": ["date desc"],
    }
    assert request.url.path == "/v1/search/query"
    assert request.headers["Authorization"] == "Bearer test-token"
    assert request.headers["Accept"] == "application/json"


async def test_filters_become_repeatable_fq_entries(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH)
    await client.records.search(
        query="black holes",
        filters=RecordFilters(
            database="astronomy",
            property=["refereed", "openaccess"],
        ),
    )
    params = last_params(httpx_mock)
    assert params["fq"] == ["database:astronomy", "property:(refereed OR openaccess)"]


async def test_mapping_filters_reach_fq(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH)
    await client.records.search(query="star", filters={"year": "2012 TO 2013"})
    assert last_params(httpx_mock)["fq"] == ["year:[2012 TO 2013]"]


async def test_fq_leaves_bracketed_ranges_and_phrases_alone(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH)
    await client.records.search(
        query="star",
        filters={"year": "[2012 TO 2013]", "first_author": "'Spergel, D.'"},
    )
    assert last_params(httpx_mock)["fq"] == [
        "year:[2012 TO 2013]",
        "first_author:'Spergel, D.'",
    ]


async def test_page_size_is_capped_at_rows_max(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH)
    await client.records.search(query="star", page_size=10_000)
    assert last_params(httpx_mock)["rows"] == ["2000"]


async def test_offset_paging_uses_start(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH)
    await client.records.search(query="star", page=3, page_size=25)
    params = last_params(httpx_mock)
    assert params["start"] == ["50"]
    assert params["rows"] == ["25"]
    assert "cursorMark" not in params


async def test_count_requests_one_row_without_cursor(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH)
    total = await client.records.count(query="star")
    assert total == SEARCH["response"]["numFound"]
    params = last_params(httpx_mock)
    assert params["rows"] == ["1"]
    assert "cursorMark" not in params


async def test_iterate_walks_cursor_until_it_repeats(client, httpx_mock):
    httpx_mock.add_response(
        json=search_envelope(
            [doc("2018a", "title")], num_found=7, next_cursor_mark="cursor-2"
        )
    )
    httpx_mock.add_response(
        json=search_envelope(
            [doc("2018b", "title")], num_found=7, next_cursor_mark="cursor-2"
        )
    )
    bibcodes = [
        record.bibcode
        async for record in client.records.iterate(query="star", sort="bibcode asc")
    ]
    assert bibcodes == ["2018a", "2018b"]
    requests = httpx_mock.get_requests()
    first = dict(requests[0].url.params)
    second = dict(requests[1].url.params)
    assert first["cursorMark"] == "*"
    assert second["cursorMark"] == "cursor-2"
    assert first["sort"] == "bibcode asc"


async def test_cursor_resumes_from_a_saved_mark(client, httpx_mock):
    httpx_mock.add_response(
        json=search_envelope([doc("2018c", "title")], next_cursor_mark=None)
    )
    page = await client.records.search(
        query="star", sort="bibcode asc", cursor="cursor-9"
    )
    assert page.results[0].bibcode == "2018c"
    assert last_params(httpx_mock)["cursorMark"] == ["cursor-9"]
    assert "start" not in last_params(httpx_mock)


async def test_get_searches_by_bibcode(client, httpx_mock):
    httpx_mock.add_response(json=SEARCH)
    record = await client.records.get("2012A&A...542A..16R")
    assert record.bibcode == "2012A&A...542A..16R"
    request = last_request(httpx_mock)
    assert request.url.params["q"] == 'bibcode:"2012A&A...542A..16R"'
    assert request.url.params["rows"] == "1"
    assert "bibcode,title" in request.url.params["fl"]


async def test_bigquery_posts_the_csv_payload(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("bigquery.json"))
    page = await client.records.bigquery(["1907AN....174...59.", "1908PA.....16..445."])
    assert page.total == 3
    assert page.results[0].bibcode == "1989LNP...334..242S"
    request = last_request(httpx_mock)
    assert request.method == "POST"
    assert request.url.path == "/v1/search/bigquery"
    params = dict(request.url.params)
    assert params["q"] == "*:*"
    assert params["rows"] == "2"
    assert request.headers["Content-Type"] == "big-query/csv"
    assert (
        request.read().decode() == "bibcode\n1907AN....174...59.\n1908PA.....16..445."
    )


async def test_bigquery_rejects_bad_lists(client):
    with pytest.raises(ConfigurationError):
        await client.records.bigquery(["x"] * 2001)
    with pytest.raises(ConfigurationError):
        await client.records.bigquery([])


async def test_batch_get_and_exists_are_unsupported(client):
    with pytest.raises(ConfigurationError):
        client.records.batch_get(["2012A&A...542A..16R"])
    with pytest.raises(ConfigurationError):
        await client.records.exists("2012A&A...542A..16R")


async def test_export_posts_the_documented_body(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("export_bibtex.json"))
    result = await client.exports.export(
        ["2015RaSc...50..916A", "2000A&AS..143...41K"],
        output_format="aastex",
        sort="first_author asc",
    )
    assert result.msg == "Retrieved 1 abstracts, starting with number 1."
    assert result.export.startswith("@ARTICLE{2015RaSc...50..916A")
    request = last_request(httpx_mock)
    assert request.method == "POST"
    assert request.url.path == "/v1/export/aastex"
    assert request.headers["Content-Type"] == "application/json"


async def test_csl_export_sends_style_and_format(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("export_bibtex.json"))
    await client.exports.csl(
        ["2015RaSc...50..916A"], style="aastex", output_format=3, journal_format=2
    )
    body = json.loads(last_request(httpx_mock).read())
    assert body == {
        "bibcode": ["2015RaSc...50..916A"],
        "style": "aastex",
        "format": 3,
        "journalformat": 2,
    }


async def test_custom_export_sends_the_format_string(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("export_bibtex.json"))
    await client.exports.custom(
        ["2015RaSc...50..916A"], format_string="%m %Y", sort="date asc"
    )
    assert json.loads(last_request(httpx_mock).read()) == {
        "bibcode": ["2015RaSc...50..916A"],
        "sort": "date asc",
        "format": "%m %Y",
    }


async def test_single_export_gets_a_quoted_bibcode_path(client, httpx_mock):
    httpx_mock.add_response(json="\\bibitem[Author(2015)]{2015RaSc...50..916A}\n")
    export = await client.exports.single("2015RaSc...50..916A")
    assert export.startswith("\\bibitem")
    request = last_request(httpx_mock)
    assert request.method == "GET"
    assert (
        request.url.path == f"/v1/export/bibtex/{quote('2015RaSc...50..916A', safe='')}"
    )


async def test_tokens_parse_sends_only_the_query(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("tokens.json"))
    analysis = await client.tokens.parse("exoplanets AND JWST")
    assert [token.value for token in analysis.tokens] == ["exoplanets", "JWST"]
    request = last_request(httpx_mock)
    assert request.url.path == "/v1/search/tokens"
    assert dict(request.url.params) == {"q": "exoplanets AND JWST"}


async def test_export_rejects_oversized_lists(client):
    with pytest.raises(ConfigurationError):
        await client.exports.export(["x"] * 2001)


async def test_metrics_compute_posts_bibcodes_and_options(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("metrics_basic.json"))
    await client.metrics.compute(
        ["2003ApJS..148..175S", "2007ApJS..170..377S"],
        types=["basic"],
    )
    request = last_request(httpx_mock)
    assert request.method == "POST"
    assert request.url.path == "/v1/metrics"
    assert json.loads(request.read()) == {
        "bibcodes": ["2003ApJS..148..175S", "2007ApJS..170..377S"],
        "types": ["basic"],
    }


async def test_metrics_histograms_narrows_the_groups(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("metrics_histograms.json"))
    await client.metrics.compute(
        ["2003ApJS..148..175S", "2007ApJS..170..377S"],
        types=["histograms"],
        histograms=["citations"],
    )
    body = json.loads(last_request(httpx_mock).read())
    assert body["histograms"] == ["citations"]
    assert body["types"] == ["histograms"]


async def test_metrics_get_reads_the_single_bibcode_route(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("metrics_single.json"))
    await client.metrics.get("2003ApJS..148..175S")
    request = last_request(httpx_mock)
    assert request.method == "GET"
    assert request.url.path == "/v1/metrics/2003ApJS..148..175S"


async def test_libraries_list_sends_paging_and_sort(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("libraries_list.json"))
    await client.libraries.list(start=0, rows=11, sort="date_created", order="asc")
    request = last_request(httpx_mock)
    assert request.url.path == "/v1/biblib/libraries"
    assert dict(request.url.params) == {
        "start": "0",
        "rows": "11",
        "sort": "date_created",
        "order": "asc",
    }


async def test_library_get_sends_document_paging_params(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("library_documents.json"))
    await client.libraries.get(
        "Z7cCXDXQRC2HxB8CA8uu2g",
        start=25,
        rows=10,
        sort="date desc",
        select=["bibcode", "title"],
        raw=False,
        notes=True,
    )
    request = last_request(httpx_mock)
    assert request.url.path == "/v1/biblib/libraries/Z7cCXDXQRC2HxB8CA8uu2g"
    assert dict(request.url.params) == {
        "start": "25",
        "rows": "10",
        "sort": "date desc",
        "fl": "bibcode,title",
        "raw": "false",
        "notes": "true",
    }


async def test_vault_get_reads_the_stored_query_route(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("vault_stored_query.json"))
    await client.vault.get("dcd173130bbbbb957eafd866baf38b2c")
    request = last_request(httpx_mock)
    assert request.url.path == "/v1/vault/query/dcd173130bbbbb957eafd866baf38b2c"


async def test_vault_execute_runs_the_stored_query_route(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("vault_execute.json"))
    await client.vault.execute("dcd173130bbbbb957eafd866baf38b2c")
    request = last_request(httpx_mock)
    assert (
        request.url.path == "/v1/vault/execute_query/dcd173130bbbbb957eafd866baf38b2c"
    )
    assert "jsonobj" not in request.headers


async def test_vault_execute_sends_the_jsonobj_override_header(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("vault_execute.json"))
    await client.vault.execute(
        "dcd173130bbbbb957eafd866baf38b2c", override={"rows": 25, "sort": "date desc"}
    )
    header = last_request(httpx_mock).headers["jsonobj"]
    assert json.loads(header) == {"rows": 25, "sort": "date desc"}
