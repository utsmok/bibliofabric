"""Outgoing request shape and parsing of the ``/lookup`` routes."""

import pytest

from bibliofabric import APIError, ConfigurationError
from bibliofabric.mesh import LookupHit

from ..conftest import hit, load_fixture

DETAILS = load_fixture("descriptor_details.json")


def last_params(httpx_mock) -> dict[str, str]:
    return dict(httpx_mock.get_requests()[-1].url.params)


async def test_descriptors_exact_builds_the_documented_query(client, httpx_mock):
    httpx_mock.add_response(json=[hit("D000001", "Calcimycin")])
    hits = await client.lookup.descriptors("Calcimycin")
    assert hits == [
        LookupHit(resource="http://id.nlm.nih.gov/mesh/D000001", label="Calcimycin")
    ]
    request = httpx_mock.get_requests()[-1]
    assert request.url.path == "/mesh/lookup/descriptor"
    assert last_params(httpx_mock) == {
        "label": "Calcimycin",
        "match": "exact",
    }
    assert request.headers["accept"] == "application/json"


async def test_descriptors_forwards_match_year_and_limit(client, httpx_mock):
    httpx_mock.add_response(json=[])
    hits = await client.lookup.descriptors(
        "asth", match="startswith", year="2025", limit=50
    )
    assert hits == []
    assert last_params(httpx_mock) == {
        "label": "asth",
        "match": "startswith",
        "year": "2025",
        "limit": "50",
    }


async def test_descriptors_validate_match_and_limit(client):
    with pytest.raises(ConfigurationError, match="match must be"):
        await client.lookup.descriptors("x", match="fuzzy")
    with pytest.raises(ConfigurationError, match="limit must be"):
        await client.lookup.descriptors("x", limit=51)
    with pytest.raises(ConfigurationError, match="limit must be"):
        await client.lookup.descriptors("x", limit=0)


async def test_terms_sends_the_term_route(client, httpx_mock):
    httpx_mock.add_response(json=[hit("T000004", "A23187")])
    hits = await client.lookup.terms("A23187", match="contains", limit=10)
    assert hits[0].resource.endswith("/T000004")
    assert httpx_mock.get_requests()[-1].url.path == "/mesh/lookup/term"
    assert last_params(httpx_mock) == {
        "label": "A23187",
        "match": "contains",
        "limit": "10",
    }


async def test_pairs_send_the_descriptor_as_full_uri(client, httpx_mock):
    httpx_mock.add_response(json=[hit("D001249Q000188", "Asthma/drug therapy")])
    hits = await client.lookup.pairs("drug therapy", "D001249")
    assert hits[0].label == "Asthma/drug therapy"
    assert httpx_mock.get_requests()[-1].url.path == "/mesh/lookup/pair"
    assert last_params(httpx_mock) == {
        "label": "drug therapy",
        "descriptor": "http://id.nlm.nih.gov/mesh/D001249",
        "match": "exact",
    }


async def test_qualifiers_send_the_descriptor_as_full_uri(client, httpx_mock):
    httpx_mock.add_response(json=[hit("Q000008", "administration & dosage")])
    hits = await client.lookup.qualifiers("http://id.nlm.nih.gov/mesh/D000001")
    assert hits[0].resource.endswith("/Q000008")
    assert httpx_mock.get_requests()[-1].url.path == "/mesh/lookup/qualifiers"
    assert last_params(httpx_mock) == {
        "descriptor": "http://id.nlm.nih.gov/mesh/D000001"
    }


async def test_details_validate_the_descriptor_overview(client, httpx_mock):
    httpx_mock.add_response(json=DETAILS)
    details = await client.lookup.details("D000001")
    assert details.descriptor == "http://id.nlm.nih.gov/mesh/D000001"
    assert details.terms[0].preferred is True
    assert details.qualifiers[0].label == "administration & dosage"
    assert details.seealso == []
    assert httpx_mock.get_requests()[-1].url.path == "/mesh/lookup/details"


async def test_years_return_the_queryable_years(client, httpx_mock):
    httpx_mock.add_response(json=["current", "2026", "2025", "2024"])
    assert await client.lookup.years() == ["current", "2026", "2025", "2024"]
    assert httpx_mock.get_requests()[-1].url.path == "/mesh/lookup/years"


async def test_labels_return_plain_strings(client, httpx_mock):
    httpx_mock.add_response(json=["Calcimycin"])
    assert await client.lookup.labels("D000001") == ["Calcimycin"]


async def test_a_non_array_lookup_answer_raises(client, httpx_mock):
    httpx_mock.add_response(json={"error": "boom"})
    with pytest.raises(APIError, match="JSON array"):
        await client.lookup.descriptors("Calcimycin")


async def test_search_is_not_available(client):
    with pytest.raises(ConfigurationError, match="does not support search"):
        await client.lookup.search(query="x")
