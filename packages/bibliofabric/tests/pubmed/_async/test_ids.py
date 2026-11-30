"""Request shape and response parsing for the ids resource (mocked)."""

import pytest

from bibliofabric import ConfigurationError

from ..conftest import esearch_envelope, load_fixture


async def test_search_sends_eutils_params(httpx_mock, client):
    httpx_mock.add_response(json=esearch_envelope(["111", "222"]))

    page = await client.ids.search(query="cancer", page_size=2)

    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/entrez/eutils/esearch.fcgi"
    assert request.url.params["db"] == "pubmed"
    assert request.url.params["retmode"] == "json"
    assert request.url.params["term"] == "cancer"
    assert request.url.params["retmax"] == "2"
    assert request.url.params["retstart"] == "0"
    assert request.url.params["tool"] == "bibliofabric-tests"
    assert page.total == 2
    assert [record.uid for record in page.results] == ["111", "222"]


async def test_offset_paging_maps_page_to_retstart(httpx_mock, client):
    httpx_mock.add_response(json=esearch_envelope(["333", "444"]))

    await client.ids.search(query="cancer", page_size=2, page=3)

    request = httpx_mock.get_requests()[0]
    assert request.url.params["retstart"] == "4"
    assert request.url.params["retmax"] == "2"


async def test_use_history_via_params_exposes_webenv(httpx_mock, client):
    body = load_fixture("esearch.json")
    httpx_mock.add_response(json=body)

    page = await client.ids.search(
        query="CRISPR review", page_size=3, params={"usehistory": "y"}
    )

    request = httpx_mock.get_requests()[0]
    assert request.url.params["usehistory"] == "y"
    assert page.meta["webenv"] == body["esearchresult"]["webenv"]
    assert page.meta["querykey"] == body["esearchresult"]["querykey"]


async def test_count_requests_retmax_zero(httpx_mock, client):
    httpx_mock.add_response(json=esearch_envelope([], count="13291"))

    total = await client.ids.count(query="CRISPR review")

    assert httpx_mock.get_requests()[0].url.params["retmax"] == "0"
    assert total == 13291


async def test_sort_param_passes_through(httpx_mock, client):
    httpx_mock.add_response(json=esearch_envelope(["1"]))

    await client.ids.search(query="cancer", page_size=1, params={"sort": "pub_date"})

    assert httpx_mock.get_requests()[0].url.params["sort"] == "pub_date"


async def test_error_envelope_raises_configuration_error(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("esearch_error.json"))

    with pytest.raises(ConfigurationError, match="Invalid db name"):
        await client.ids.search(query="x", params={"db": "nosuchdb"})


async def test_get_is_unsupported(client):
    with pytest.raises(ConfigurationError, match="does not support get"):
        await client.ids.get("111")
