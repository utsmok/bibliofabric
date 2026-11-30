"""Request shape and XML parsing for the records resource (mocked)."""

import pytest

from bibliofabric import APIError, NotFoundError

from ..conftest import esearch_history_envelope, load_fixture_text


async def test_get_by_uid_parses_the_xml(httpx_mock, client):
    httpx_mock.add_response(text=load_fixture_text("efetch.xml"))

    record = await client.records.get("29141180")

    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/entrez/eutils/efetch.fcgi"
    assert request.url.params["db"] == "pubmed"
    assert request.url.params["retmode"] == "xml"
    assert record.pmid == "29141180"
    assert record.title and "cancer" in record.title.lower() or record.title
    assert record.pubmed_data is not None


async def test_get_unknown_uid_raises_not_found(httpx_mock, client):
    httpx_mock.add_response(
        text=(
            '<?xml version="1.0" encoding="UTF-8" ?>\n'
            "<PubmedArticleSet>\n</PubmedArticleSet>"
        )
    )

    with pytest.raises(NotFoundError):
        await client.records.get("99999999999")


async def test_http_400_error_body_raises_api_error(httpx_mock, client):
    httpx_mock.add_response(status_code=400, text=load_fixture_text("efetch_error.xml"))

    with pytest.raises(APIError):
        await client.records.get("notanid")


async def test_by_ids_chunks_at_200(httpx_mock, client):
    text = load_fixture_text("efetch.xml")
    httpx_mock.add_response(text=text)
    httpx_mock.add_response(text=text)

    ids = [str(index) for index in range(250)]
    records = await client.records.by_ids(ids)

    assert len(records) == 2
    first_request, second_request = httpx_mock.get_requests()
    assert first_request.url.params["id"].count(",") == 199
    assert second_request.url.params["id"].count(",") == 49


async def test_by_ids_empty_input_makes_no_request(httpx_mock, client):
    records = await client.records.by_ids([])

    assert records == []
    assert httpx_mock.get_requests() == []


async def test_search_runs_history_flow(httpx_mock, client):
    httpx_mock.add_response(json=esearch_history_envelope(["29141180"]))
    httpx_mock.add_response(text=load_fixture_text("efetch.xml"))

    page = await client.records.search(query="CRISPR", page_size=1)

    esearch_request, efetch_request = httpx_mock.get_requests()
    assert esearch_request.url.params["usehistory"] == "y"
    assert efetch_request.url.params["query_key"] == "1"
    assert efetch_request.url.params["WebEnv"] == "MCID_test"
    assert efetch_request.url.params["retstart"] == "0"
    assert efetch_request.url.params["retmax"] == "1"
    assert page.total == 1
    assert page.results[0].pmid == "29141180"


async def test_search_offset_pages_by_retstart(httpx_mock, client):
    httpx_mock.add_response(json=esearch_history_envelope(["29141180"]))
    httpx_mock.add_response(text=load_fixture_text("efetch.xml"))

    page = await client.records.search(query="CRISPR", page_size=1, start=5)

    assert httpx_mock.get_requests()[1].url.params["retstart"] == "5"
    assert page.page == 6


async def test_iterate_walks_until_empty_page(httpx_mock, client):
    httpx_mock.add_response(json=esearch_history_envelope(["29141180"]))
    httpx_mock.add_response(text=load_fixture_text("efetch.xml"))
    httpx_mock.add_response(json=esearch_history_envelope([]))

    collected = await client.records.collect(query="CRISPR", page_size=1)

    assert [record.pmid for record in collected] == ["29141180"]


async def test_record_fields_parse_from_real_xml(httpx_mock, client):
    httpx_mock.add_response(text=load_fixture_text("efetch.xml"))

    record = await client.records.get("29141180")

    citation = record.medline_citation
    assert citation is not None
    assert citation.status == "MEDLINE"
    article = citation.article
    assert article is not None
    assert article.journal is not None
    assert article.journal.iso_abbreviation
    assert article.journal.journal_issue is not None
    assert article.journal.journal_issue.pub_date is not None
    assert article.journal.journal_issue.pub_date.year == "2019"
    assert article.languages == ["eng"]
    assert article.title and len(article.title) > 20
    if article.abstract_sections:
        assert article.abstract_sections[0].text


async def test_doi_and_pmcid_properties(httpx_mock, client):
    httpx_mock.add_response(text=load_fixture_text("efetch.xml"))

    record = await client.records.get("29141180")

    id_types = {
        article_id.id_type: article_id.value
        for article_id in record.pubmed_data.article_ids
    }
    assert record.doi == id_types.get("doi")
    assert record.pmcid == id_types.get("pmc")
