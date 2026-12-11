"""Outgoing request shape and parsing of the ``/sparql`` endpoint."""

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.mesh import SparqlResult

from ..conftest import sparql_result

QUERY = "SELECT ?d WHERE { ?d a <http://id.nlm.nih.gov/mesh/vocab#TopicalDescriptor> }"


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


def last_params(httpx_mock) -> dict[str, str]:
    return dict(last_request(httpx_mock).url.params)


async def test_query_sends_the_endpoint_parameters(client, httpx_mock):
    httpx_mock.add_response(
        json=sparql_result("d", ["http://id.nlm.nih.gov/mesh/D000001"])
    )
    result = await client.sparql.query(QUERY)
    assert isinstance(result, SparqlResult)
    assert result.rows() == [{"d": "http://id.nlm.nih.gov/mesh/D000001"}]
    request = last_request(httpx_mock)
    assert request.url.path == "/mesh/sparql"
    assert request.method == "GET"
    assert last_params(httpx_mock) == {
        "query": QUERY,
        "inference": "false",
        "offset": "0",
        "limit": "1000",
    }
    assert request.headers["accept"] == "application/sparql-results+json"


async def test_query_forwards_inference_offset_limit_and_year(client, httpx_mock):
    httpx_mock.add_response(json=sparql_result("d", []))
    await client.sparql.query(
        QUERY, inference=True, offset=1000, limit=100, year="2025"
    )
    assert last_params(httpx_mock) == {
        "query": QUERY,
        "inference": "true",
        "offset": "1000",
        "limit": "100",
        "year": "2025",
    }


async def test_query_post_sends_a_form_body(client, httpx_mock):
    httpx_mock.add_response(json=sparql_result("d", []))
    await client.sparql.query_post(QUERY, limit=10)
    request = last_request(httpx_mock)
    assert request.method == "POST"
    assert request.url.path == "/mesh/sparql"
    # The endpoint answers XML without an explicit JSON Accept header.
    assert request.headers["accept"] == "application/sparql-results+json"
    body = request.read().decode()
    assert f"query={QUERY}" in body.replace("%20", "+") or "SELECT" in body
    assert "limit=10" in body


async def test_a_blank_query_is_rejected(client):
    with pytest.raises(ConfigurationError, match="non-empty"):
        await client.sparql.query("   ")


async def test_query_text_sends_format_and_accept(client, httpx_mock):
    httpx_mock.add_response(text="d\nhttp://id.nlm.nih.gov/mesh/D000001\n")
    body = await client.sparql.query_text(QUERY, output_format="CSV", year="2024")
    assert body.startswith("d\n")
    assert last_params(httpx_mock) == {
        "query": QUERY,
        "format": "CSV",
        "inference": "false",
        "year": "2024",
    }
    assert last_request(httpx_mock).headers["accept"] == "text/csv"


async def test_query_text_rejects_unknown_formats(client):
    with pytest.raises(ConfigurationError, match="output_format must be"):
        await client.sparql.query_text(QUERY, output_format="yaml")


async def test_iterate_pages_through_the_offset(client, httpx_mock):
    page = sparql_result(
        "d", [f"http://id.nlm.nih.gov/mesh/D{i:06d}" for i in range(3)]
    )
    httpx_mock.add_response(json=page)
    httpx_mock.add_response(
        json=sparql_result("d", ["http://id.nlm.nih.gov/mesh/D999999"])
    )
    rows = [
        binding["d"].value
        async for binding in client.sparql.iterate(QUERY, page_size=3)
    ]
    assert len(rows) == 4
    assert rows[-1] == "http://id.nlm.nih.gov/mesh/D999999"
    offsets = [dict(r.url.params)["offset"] for r in httpx_mock.get_requests()]
    assert offsets == ["0", "3"]


async def test_iterate_stops_at_the_limit(client, httpx_mock):
    page = sparql_result(
        "d", [f"http://id.nlm.nih.gov/mesh/D{i:06d}" for i in range(3)]
    )
    httpx_mock.add_response(json=page)
    rows = [
        binding async for binding in client.sparql.iterate(QUERY, page_size=3, limit=2)
    ]
    assert len(rows) == 2
    assert len(httpx_mock.get_requests()) == 1


async def test_iterate_sends_no_request_for_limit_zero(client, httpx_mock):
    rows = [binding async for binding in client.sparql.iterate(QUERY, limit=0)]
    assert rows == []
    assert httpx_mock.get_requests() == []


async def test_iterate_rejects_bad_page_sizes(client):
    with pytest.raises(ConfigurationError, match="page_size must be"):
        [b async for b in client.sparql.iterate(QUERY, page_size=1001)]
    with pytest.raises(ConfigurationError, match="page_size must be"):
        [b async for b in client.sparql.iterate(QUERY, page_size=0)]


async def test_query_rejects_bad_limits_and_offsets(client):
    with pytest.raises(ConfigurationError, match="limit must be"):
        await client.sparql.query(QUERY, limit=0)
    with pytest.raises(ConfigurationError, match="limit must be"):
        await client.sparql.query(QUERY, limit=1001)
    with pytest.raises(ConfigurationError, match="offset must be"):
        await client.sparql.query(QUERY, offset=-1)
    with pytest.raises(ConfigurationError, match="year must be"):
        await client.sparql.query(QUERY, year=" ")


async def test_iterate_rejects_a_query_with_its_own_paging_clause(client):
    """An inline LIMIT or OFFSET would truncate or repeat the walk."""
    with pytest.raises(ConfigurationError, match="LIMIT or OFFSET"):
        [b async for b in client.sparql.iterate(QUERY + " LIMIT 10")]
    with pytest.raises(ConfigurationError, match="LIMIT or OFFSET"):
        [b async for b in client.sparql.iterate("SELECT * WHERE { ?s ?p ?o } offset 3")]
    assert True
