"""Outgoing request shape and parsing of the Solr-backed search routes."""

from bibliofabric import Page
from bibliofabric.ols import OlsTerm

from ..conftest import load_fixture


def last_params(httpx_mock) -> dict[str, str]:
    return dict(httpx_mock.get_requests()[-1].url.params)


async def test_search_sends_the_documented_query(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("search.json"))
    await client.search("diabetes mellitus", ontology="efo", rows=5)
    request = httpx_mock.get_requests()[-1]
    assert request.url.path == "/ols4/api/search"
    assert last_params(httpx_mock) == {
        "q": "diabetes mellitus",
        "ontology": "efo",
        "rows": "5",
    }
    assert request.headers["accept"] == "application/json"


async def test_search_parses_a_recorded_answer(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("search.json"))
    page = await client.search("diabetes mellitus")
    assert isinstance(page, Page)
    assert page.total == 10382
    assert [term.iri for term in page][:1] == [
        "http://purl.obolibrary.org/obo/HP_0000819"
    ]
    first = page.results[0]
    assert isinstance(first, OlsTerm)
    assert first.label == "Diabetes mellitus"
    assert first.ontology_name == "hp"
    assert first.obo_id == "HP:0000819"
    assert first.short_form == "HP_0000819"
    assert first.description == [
        "A group of abnormalities characterized by hyperglycemia and glucose "
        "intolerance."
    ]
    assert first.synonyms == []
    # The rest of the Solr envelope stays in Page.meta.
    assert "responseHeader" in page.meta
    assert "facet_counts" in page.meta


async def test_search_omits_defaulted_optional_parameters(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("search.json"))
    await client.search("diabetes mellitus")
    assert last_params(httpx_mock) == {"q": "diabetes mellitus"}


async def test_select_builds_the_documented_query(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("select.json"))
    terms = await client.select("diabet", ontology="efo", rows=3)
    request = httpx_mock.get_requests()[-1]
    assert request.url.path == "/ols4/api/select"
    assert last_params(httpx_mock) == {
        "q": "diabet",
        "ontology": "efo",
        "rows": "3",
    }
    assert [term.short_form for term in terms][:1] == ["EFO_1001503"]
    assert terms[0].label == "type II diabetes mellitus with acanthosis nigricans"
    # Select docs stay lean: no synonyms key (the search and term routes have it).
    assert terms[0].synonyms == []
