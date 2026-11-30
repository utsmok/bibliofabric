"""Parsing of documented answer shapes into the typed models."""

from bibliofabric.nasads import Doc, ExportResult, TokenAnalysis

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
