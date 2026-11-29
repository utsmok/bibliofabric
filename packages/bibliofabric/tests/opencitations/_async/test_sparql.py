"""Request shape and result parsing of the two SPARQL endpoints."""

from urllib.parse import parse_qs

import pytest

from bibliofabric import APIError, ConfigurationError, ValidationError

from ..conftest import load_fixture, load_fixture_json

SELECT_QUERY = "SELECT ?ci ?citing ?cited WHERE { ?ci a cito:Citation } LIMIT 2"
CONSTRUCT_QUERY = "CONSTRUCT { ?ci cito:hasCitingEntity ?citing } WHERE { ?ci ?p ?o }"
JSON_HEADERS = {"content-type": "application/sparql-results+json"}
ACCEPT_HEADERS = {
    "json": "application/sparql-results+json",
    "xml": "application/sparql-results+xml",
    "csv": "text/csv",
    "tsv": "text/tab-separated-values",
    "n-triples": "application/n-triples",
}


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


async def test_index_sparql_sends_get_and_parses_terms(client, httpx_mock):
    httpx_mock.add_response(
        json=load_fixture_json("sparql_index.json"), headers=JSON_HEADERS
    )
    result = await client.index.sparql(SELECT_QUERY)
    request = last_request(httpx_mock)
    assert request.method == "GET"
    assert str(request.url).startswith("https://sparql.opencitations.net/index?")
    assert request.url.params["query"] == SELECT_QUERY
    assert request.headers["accept"] == "application/sparql-results+json"
    assert result.head.vars == ["ci", "citing", "cited"]
    assert result.results is not None
    assert result.results.bindings[0]["ci"].type == "uri"
    assert result.rows()[0]["ci"] == "https://w3id.org/oc/index/ci/0601-061203747253"
    assert result.meta == {"query-time-ms": 214, "result-size-total": 2}
    assert result.boolean is None


async def test_meta_sparql_keeps_datatypes(client, httpx_mock):
    httpx_mock.add_response(
        json=load_fixture_json("sparql_meta.json"), headers=JSON_HEADERS
    )
    result = await client.meta.sparql(SELECT_QUERY)
    request = last_request(httpx_mock)
    assert str(request.url).startswith("https://sparql.opencitations.net/meta?")
    assert request.url.params["query"] == SELECT_QUERY
    assert result.results is not None
    date = result.results.bindings[0]["date"]
    assert date.datatype == "http://www.w3.org/2001/XMLSchema#gYearMonth"
    assert date.value == "1999-10"
    assert result.results.bindings[1]["title"].datatype is None
    assert result.rows()[1]["date"] == "1999-05-01"


async def test_language_tag_and_bnode_terms(client, httpx_mock):
    httpx_mock.add_response(
        json={
            "head": {"vars": ["label", "node"]},
            "results": {
                "bindings": [
                    {
                        "label": {
                            "type": "literal",
                            "value": "Titel",
                            "xml:lang": "de",
                        },
                        "node": {"type": "bnode", "value": "bn404814857120584000"},
                    }
                ]
            },
        },
        headers=JSON_HEADERS,
    )
    result = await client.meta.sparql(SELECT_QUERY)
    assert result.results is not None
    binding = result.results.bindings[0]
    assert binding["label"].xml_lang == "de"
    assert binding["label"].model_dump(by_alias=True) == {
        "type": "literal",
        "value": "Titel",
        "datatype": None,
        "xml_lang": "de",
    }
    assert binding["node"].type == "bnode"


async def test_post_sends_the_query_in_a_form_body(client, httpx_mock):
    httpx_mock.add_response(
        json=load_fixture_json("sparql_index.json"), headers=JSON_HEADERS
    )
    await client.index.sparql(SELECT_QUERY, method="POST")
    request = last_request(httpx_mock)
    assert request.method == "POST"
    assert str(request.url) == "https://sparql.opencitations.net/index"
    assert request.headers["content-type"] == "application/x-www-form-urlencoded"
    assert request.headers["accept"] == "application/sparql-results+json"
    assert parse_qs(request.read().decode()) == {"query": [SELECT_QUERY]}


async def test_a_lowercase_post_is_uppercased_and_sent(client, httpx_mock):
    """``"post"`` selects the form body instead of silently becoming a GET."""
    httpx_mock.add_response(
        json=load_fixture_json("sparql_index.json"), headers=JSON_HEADERS
    )
    result = await client.meta.sparql(SELECT_QUERY, method="post")
    request = last_request(httpx_mock)
    assert request.method == "POST"
    assert str(request.url) == "https://sparql.opencitations.net/meta"
    assert parse_qs(request.read().decode()) == {"query": [SELECT_QUERY]}
    assert result.results is not None


async def test_an_unsupported_method_raises_without_request(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="must be 'GET' or 'POST'"):
        await client.index.sparql(SELECT_QUERY, method="PUT")
    assert not httpx_mock.get_requests()


async def test_ask_answer_reads_boolean(client, httpx_mock):
    httpx_mock.add_response(
        json=load_fixture_json("sparql_ask.json"), headers=JSON_HEADERS
    )
    result = await client.index.sparql("ASK { ?s ?p ?o }")
    assert result.boolean is True
    assert result.head.vars == []
    assert result.results is None
    assert result.rows() == []


async def test_sparql_text_returns_the_raw_body(client, httpx_mock):
    httpx_mock.add_response(
        text=load_fixture("sparql_construct.ttl"),
        headers={"content-type": "text/turtle"},
    )
    text = await client.index.sparql_text(CONSTRUCT_QUERY)
    request = last_request(httpx_mock)
    assert request.method == "GET"
    assert request.headers["accept"] == "text/turtle"
    assert request.url.params["query"] == CONSTRUCT_QUERY
    assert text.startswith("<https://w3id.org/oc/index/ci/0601-061203747253>")


@pytest.mark.parametrize("output_format", sorted(ACCEPT_HEADERS))
async def test_sparql_text_selects_the_accept_header_per_format(
    client, httpx_mock, output_format
):
    httpx_mock.add_response(text="body")
    await client.meta.sparql_text(SELECT_QUERY, output_format=output_format)
    assert last_request(httpx_mock).headers["accept"] == ACCEPT_HEADERS[output_format]


async def test_sparql_text_post_sends_a_form_body(client, httpx_mock):
    httpx_mock.add_response(text="body")
    await client.meta.sparql_text(
        CONSTRUCT_QUERY, output_format="n-triples", method="POST"
    )
    request = last_request(httpx_mock)
    assert request.method == "POST"
    assert request.headers["accept"] == "application/n-triples"
    assert parse_qs(request.read().decode()) == {"query": [CONSTRUCT_QUERY]}


async def test_a_bad_format_raises_without_request(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="SPARQL output_format"):
        await client.index.sparql_text(CONSTRUCT_QUERY, output_format="rdf")
    assert not httpx_mock.get_requests()


@pytest.mark.parametrize("method", ["GET", "POST"])
async def test_an_empty_query_raises_without_request(client, httpx_mock, method):
    with pytest.raises(ConfigurationError, match="non-empty"):
        await client.index.sparql("   ", method=method)
    with pytest.raises(ConfigurationError, match="non-empty"):
        await client.meta.sparql_text("", method=method)
    assert not httpx_mock.get_requests()


async def test_an_invalid_query_raises_api_error_with_the_server_message(
    client, httpx_mock
):
    httpx_mock.add_response(
        json=load_fixture_json("sparql_error.json"), status_code=400
    )
    with pytest.raises(APIError, match="Invalid SPARQL query"):
        await client.index.sparql("SELECT nonsense")


async def test_an_answer_that_is_not_a_sparql_result_raises(client, httpx_mock):
    httpx_mock.add_response(json=["not", "a", "result"], headers=JSON_HEADERS)
    with pytest.raises(ValidationError, match="Failed to validate SparqlResult"):
        await client.meta.sparql(SELECT_QUERY)
