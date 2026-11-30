"""The resolution routes: request shape, typed answers, and error mapping."""

import pytest

from bibliofabric.exceptions import ConfigurationError, NotFoundError, ValidationError

from ..conftest import load_fixture


async def test_resolve_returns_sorted_resources(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("resolution_taxonomy.json"))
    resolved = await client.resolve("taxonomy:9606")
    assert [r.namespace_prefix for r in resolved] == ["taxonomy", "taxonomy"]
    request = httpx_mock.get_requests()[0]
    assert str(request.url) == ("https://resolver.api.identifiers.org/taxonomy:9606")


async def test_resolve_accepts_provider_code_curie(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("resolution_taxonomy.json"))
    await client.resolve("pdbe/pdb:2gc4")
    assert str(httpx_mock.get_requests()[0].url).endswith("/pdbe/pdb:2gc4")


async def test_resolve_maps_400_envelope_to_not_found(client, httpx_mock):
    httpx_mock.add_response(status_code=400, json=load_fixture("resolution_error.json"))
    with pytest.raises(NotFoundError) as raised:
        await client.resolve("zzznotaprefix:1")
    assert "NOT A NAMESPACE" in str(raised.value)
    assert raised.value.body["payload"]["resolvedResources"] is None


async def test_resolve_requires_a_curie(client):
    with pytest.raises(ConfigurationError):
        await client.resolve("   ")


async def test_reverse_returns_one_match(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("resolution_reverse.json"))
    match = await client.reverse(
        "https://www.ebi.ac.uk/intact/interaction/EBI-2307691",
        accession="EBI-2307691",
    )
    assert match is not None
    assert match.prefix == "intact"
    request = httpx_mock.get_requests()[0]
    assert request.method == "POST"
    assert str(request.url).endswith("/reverse/byPrefix")
    assert request.read() == (
        b'{"apiVersion":"1.0","payload":{"url":"https://www.ebi.ac.uk/intact/'
        b'interaction/EBI-2307691","accession":"EBI-2307691"}}'
    )


async def test_reverse_answers_none_on_204(client, httpx_mock):
    httpx_mock.add_response(status_code=204)
    assert await client.reverse("https://example.com/nothing") is None


async def test_similar_returns_the_match_list(client, httpx_mock):
    httpx_mock.add_response(json=load_fixture("resolution_similar.json"))
    matches = await client.similar(
        "https://www.ebi.ac.uk/intact/interaction/EBI-2307691"
    )
    assert [m.prefix for m in matches] == ["intact", "intact.molecule"]


async def test_reverse_requires_a_url(client):
    with pytest.raises(ConfigurationError):
        await client.reverse("  ")


async def test_malformed_resolution_answer_raises_validation_error(client, httpx_mock):
    httpx_mock.add_response(json={"apiVersion": "1.0", "payload": "not-an-object"})
    with pytest.raises(ValidationError):
        await client.resolve("taxonomy:9606")
