"""The shared SPARQL sender: request shape, errors, and result validation."""

from urllib.parse import parse_qs

import pytest

from bibliofabric import ConfigurationError, ValidationError
from bibliofabric._async.sparql import run_sparql, send_sparql

ENDPOINT = "https://sparql.example.org/query"
QUERY = "SELECT ?s WHERE { ?s ?p ?o }"
ENVELOPE = {
    "head": {"vars": ["s"]},
    "results": {"bindings": [{"s": {"type": "uri", "value": "http://x/Q1"}}]},
}


async def test_blank_query_raises_before_any_request(httpx_mock, make_client):
    client = make_client()
    for method in ("GET", "POST"):
        with pytest.raises(
            ConfigurationError, match="The SPARQL query must be non-empty."
        ):
            await send_sparql(client, ENDPOINT, "   ", method=method)
    assert httpx_mock.get_requests() == []


async def test_invalid_method_raises_with_uppercased_value(httpx_mock, make_client):
    with pytest.raises(ConfigurationError, match="must be 'GET' or 'POST', got 'PUT'"):
        await send_sparql(make_client(), ENDPOINT, QUERY, method="put")
    assert httpx_mock.get_requests() == []


async def test_get_sends_query_and_extra_params_as_parameters(httpx_mock, make_client):
    httpx_mock.add_response(json=ENVELOPE)
    await send_sparql(make_client(), ENDPOINT, QUERY, extra_params={"format": "json"})
    request = httpx_mock.get_requests()[0]
    assert request.method == "GET"
    assert request.url.params["query"] == QUERY
    assert request.url.params["format"] == "json"


async def test_post_sends_query_and_extra_params_as_form_body(httpx_mock, make_client):
    httpx_mock.add_response(json=ENVELOPE)
    await send_sparql(
        make_client(), ENDPOINT, QUERY, method="post", extra_params={"format": "json"}
    )
    request = httpx_mock.get_requests()[0]
    assert request.method == "POST"
    assert request.headers["content-type"].startswith(
        "application/x-www-form-urlencoded"
    )
    assert parse_qs(request.read().decode()) == {
        "query": [QUERY],
        "format": ["json"],
    }


async def test_post_retries_a_transient_503(httpx_mock, make_client):
    httpx_mock.add_response(status_code=503, headers={"Retry-After": "0"})
    httpx_mock.add_response(json=ENVELOPE)
    await send_sparql(make_client(), ENDPOINT, QUERY, method="POST")
    assert len(httpx_mock.get_requests()) == 2


async def test_accept_header_travels_when_given(httpx_mock, make_client):
    httpx_mock.add_response(json=ENVELOPE)
    await send_sparql(
        make_client(), ENDPOINT, QUERY, accept="application/sparql-results+json"
    )
    request = httpx_mock.get_requests()[0]
    assert request.headers["accept"] == "application/sparql-results+json"


async def test_timeout_reaches_the_built_request(httpx_mock, make_client):
    httpx_mock.add_response(json=ENVELOPE)
    await send_sparql(make_client(), ENDPOINT, QUERY, timeout=5.0)
    request = httpx_mock.get_requests()[0]
    assert request.extensions["timeout"] == {
        "connect": 5.0,
        "read": 5.0,
        "write": 5.0,
        "pool": 5.0,
    }


async def test_run_sparql_validates_a_select_answer(httpx_mock, make_client):
    httpx_mock.add_response(json=ENVELOPE)
    result = await run_sparql(make_client(), ENDPOINT, QUERY)
    assert result.head.vars == ["s"]
    assert result.rows() == [{"s": "http://x/Q1"}]


async def test_run_sparql_reads_an_ask_boolean(httpx_mock, make_client):
    httpx_mock.add_response(json={"head": {}, "boolean": True})
    result = await run_sparql(make_client(), ENDPOINT, "ASK { ?s ?p ?o }")
    assert result.boolean is True
    assert result.rows() == []


async def test_run_sparql_attaches_request_and_response_on_invalid_body(
    httpx_mock, make_client
):
    httpx_mock.add_response(json={"head": {}})
    with pytest.raises(ValidationError) as excinfo:
        await run_sparql(make_client(), ENDPOINT, QUERY)
    error = excinfo.value
    assert error.response is not None
    assert error.response.status_code == 200
    assert error.request is not None
    assert error.request.method == "GET"
