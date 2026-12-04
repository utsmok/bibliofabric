"""Parsing of documented answer shapes into the typed models."""

import json

from bibliofabric import Page
from bibliofabric.nasads import (
    Doc,
    ExportResult,
    LibraryContents,
    LibraryList,
    MetricsResponse,
    StoredQuery,
    TokenAnalysis,
)

from ..conftest import doc, load_fixture, search_envelope


async def test_search_parses_documented_record(client, httpx_mock):
    payload = load_fixture("search_page.json")
    httpx_mock.add_response(json=payload)
    page = await client.records.search(query="bibcode:2012A&A...542A..16R")
    record = page.results[0]
    assert isinstance(record, Doc)
    assert record.bibcode == "2012A&A...542A..16R"
    assert record.title == [
        "X-ray properties of radio-selected star forming galaxies in the Chandra-COSMOS survey"
    ]
    assert record.author[0] == "Ranalli, P."
    assert record.citation_count == 42
    assert record.year == 2012
    assert record.property == payload["response"]["docs"][0]["property"]
    assert record.identifier[-1] == "arXiv:1204.4485"


async def test_page_meta_carries_envelope_extras(client, httpx_mock):
    httpx_mock.add_response(
        json=search_envelope(
            [doc("2019b", "T")],
            num_found=5,
            start=0,
            next_cursor_mark="cursor-next",
            highlighting={"12345": {"title": ["<em>T</em>"]}},
        )
    )
    page = await client.records.search(query="star", cursor="*")
    assert page.total == 5
    assert page.next_cursor == "cursor-next"
    assert page.meta["responseHeader"]["QTime"] == 7
    assert page.meta["highlighting"] == {"12345": {"title": ["<em>T</em>"]}}
    assert page.meta["numFound"] == 5


async def test_page_meta_without_highlights(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("search_page.json"))
    page = await client.records.search(query="star")
    assert "highlighting" not in page.meta
    assert page.meta["numFound"] == 1


async def test_unknown_doc_fields_survive_in_extra(client, httpx_mock):
    httpx_mock.add_response(
        json=search_envelope([doc("2020c", "T", brand_new_field=7)])
    )
    page = await client.records.search(query="star")
    record = page.results[0]
    assert record.model_extra["brand_new_field"] == 7


async def test_export_result_parses_msg_and_export(client, httpx_mock):
    payload = load_fixture("export_bibtex.json")
    httpx_mock.add_response(json=payload)
    result = await client.exports.export(["2015RaSc...50..916A"])
    assert isinstance(result, ExportResult)
    assert result.msg == payload["msg"]
    assert result.export == payload["export"]


async def test_tokens_parse_into_token_models(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("tokens.json"))
    analysis = await client.tokens.parse("exoplanets JWST")
    assert isinstance(analysis, TokenAnalysis)
    assert analysis.tokens[0].type == "QNORMAL"
    assert analysis.tokens[1].tokens == ["JWST"]


async def test_coercions_absorb_missing_and_null_values(client, httpx_mock):
    httpx_mock.add_response(
        json=search_envelope(
            [{"bibcode": "2021d", "title": None, "author": ["One", None, "Two"]}]
        )
    )
    record = (await client.records.search(query="star")).results[0]
    assert record.title == []
    assert record.author == ["One", "Two"]
    assert record.citation_count == 0


async def test_metrics_parse_into_typed_sections(client, httpx_mock):
    payload = load_fixture("metrics_all.json")
    httpx_mock.add_response(json=payload)
    metrics = await client.metrics.compute(
        ["2003ApJS..148..175S", "2007ApJS..170..377S", "1999ApJ...511..115W"]
    )
    assert isinstance(metrics, MetricsResponse)
    assert metrics.basic_stats.number_of_papers == 2
    assert metrics.basic_stats.total_number_of_reads == 11
    assert metrics.basic_stats_refereed.normalized_paper_count == 1.629
    assert metrics.citation_stats.total_number_of_citations == 1553
    assert metrics.citation_stats.self_citations == ["2003ApJS..148..175S"]
    assert metrics.indicators.h == 2
    assert metrics.indicators.m == 0.06
    assert metrics.indicators.tori == 1.25
    assert metrics.histograms.publications["all publications"]["2003"] == 1
    assert (
        metrics.histograms.citations["refereed to refereed normalized"]["2008"] == 87.1
    )
    assert metrics.time_series["read10"]["2023"] == 8.285
    assert metrics.skipped_bibcodes == ["1999ApJ...511..115W"]


async def test_metrics_leaves_unrequested_sections_none(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("metrics_basic.json"))
    metrics = await client.metrics.compute(
        ["2003ApJS..148..175S", "2007ApJS..170..377S"], types=["basic"]
    )
    assert metrics.basic_stats is not None
    assert metrics.citation_stats is None
    assert metrics.indicators is None
    assert metrics.histograms is None


async def test_metrics_single_route_has_no_indicators(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("metrics_single.json"))
    metrics = await client.metrics.get("2003ApJS..148..175S")
    assert metrics.indicators is None
    assert metrics.time_series is None
    assert metrics.histograms.publications["refereed publications"]["2007"] == 1


async def test_libraries_parse_into_library_models(client, httpx_mock):
    payload = load_fixture("libraries_list.json")
    httpx_mock.add_response(json=payload)
    libraries = await client.libraries.list()
    assert isinstance(libraries, LibraryList)
    assert libraries.count == 2
    assert libraries.libraries[0].name == "API Library"
    assert libraries.libraries[0].id == "Z7cCXDXQRC2HxB8CA8uu2g"
    assert libraries.libraries[0].public is True
    assert libraries.libraries[0].permission == "owner"
    assert libraries.libraries[1].num_documents == 0


async def test_library_contents_parse_documents_and_updates(client, httpx_mock):
    payload = load_fixture("library_documents.json")
    httpx_mock.add_response(json=payload)
    library = await client.libraries.get("Z7cCXDXQRC2HxB8CA8uu2g")
    assert isinstance(library, LibraryContents)
    assert library.metadata.name == "API Library"
    assert library.metadata.num_documents == 2
    assert library.documents == ["1975CMaPh..43..199H", "1973PhRvD...7.2333B"]
    assert library.solr["response"]["numFound"] == 2
    assert library.updates.num_updated == 0
    assert library.notes is None


async def test_stored_query_parses_the_documented_answer(client, httpx_mock):
    payload = load_fixture("vault_stored_query.json")
    httpx_mock.add_response(json=payload)
    query = await client.vault.get("dcd173130bbbbb957eafd866baf38b2c")
    assert isinstance(query, StoredQuery)
    assert query.numfound == 9
    assert query.qid == "dcd173130bbbbb957eafd866baf38b2c"
    assert json.loads(query.query)["query"] == "fq=%7B%21bitset%7D&q=%2A%3A%2A"


async def test_vault_execute_returns_a_search_page(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("vault_execute.json"))
    page = await client.vault.execute("dcd173130bbbbb957eafd866baf38b2c")
    assert isinstance(page, Page)
    assert [record.id for record in page] == ["10690723", "11057363", "10564749"]
    assert page.total == 9
    assert page.next_cursor is None
