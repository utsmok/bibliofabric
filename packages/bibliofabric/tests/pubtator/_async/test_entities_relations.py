"""Request shape and response parsing of the entity and relation resources."""

import pytest

from bibliofabric import APIError

from ..conftest import load_fixture


async def test_autocomplete_sends_query_concept_and_limit(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("autocomplete.json"))

    matches = await client.entities.autocomplete(
        "remdesivir", concept="chemical", limit=3
    )

    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/research/pubtator3-api/entity/autocomplete/"
    assert request.url.params["query"] == "remdesivir"
    assert request.url.params["concept"] == "chemical"
    assert request.url.params["limit"] == "3"
    assert matches[0].id == "@CHEMICAL_remdesivir"
    assert matches[0].biotype == "chemical"
    assert matches[0].db == "ncbi_mesh"
    assert matches[0].db_id == "C000606551"
    assert matches[0].name == "remdesivir"


async def test_autocomplete_without_filters(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("autocomplete.json"))

    matches = await client.entities.autocomplete("remdesivir")

    request = httpx_mock.get_requests()[0]
    assert request.url.params["query"] == "remdesivir"
    assert "concept" not in request.url.params
    assert "limit" not in request.url.params
    assert len(matches) == 3


async def test_autocomplete_rejects_a_non_list_body(httpx_mock, client):
    httpx_mock.add_response(json={"detail": "error"})

    with pytest.raises(APIError, match="JSON array"):
        await client.entities.autocomplete("remdesivir")


async def test_related_sends_e1_e2_and_type(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("relations.json"))

    relations = await client.relations.related(
        "@GENE_CFTR", target="@DISEASE_Cystic_Fibrosis", relation_type="inhibit"
    )

    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/research/pubtator3-api/relations"
    assert request.url.params["e1"] == "@GENE_CFTR"
    assert request.url.params["e2"] == "@DISEASE_Cystic_Fibrosis"
    assert request.url.params["type"] == "inhibit"
    assert len(relations) == 3
    assert relations[0].type == "associate"
    assert relations[0].source == "@DISEASE_Cystic_Fibrosis"
    assert relations[0].target == "@GENE_CFTR"
    assert relations[0].publications == 6242


async def test_related_without_target(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("relations.json"))

    relations = await client.relations.related("@GENE_CFTR")

    request = httpx_mock.get_requests()[0]
    assert request.url.params["e1"] == "@GENE_CFTR"
    assert "e2" not in request.url.params
    assert "type" not in request.url.params
    assert len(relations) == 3
