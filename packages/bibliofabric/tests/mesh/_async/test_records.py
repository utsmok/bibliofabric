"""Outgoing request shape and parsing of the ``/{id}.json`` record routes."""

import pytest

from bibliofabric import ConfigurationError, NotFoundError
from bibliofabric.mesh import MeshRecord

from ..conftest import load_fixture

DESCRIPTOR = load_fixture("descriptor_record.json")
TERM = load_fixture("term_record.json")
QUALIFIER = load_fixture("qualifier_record.json")


async def test_get_builds_the_json_route_and_parses_the_record(client, httpx_mock):
    httpx_mock.add_response(json=DESCRIPTOR)
    record = await client.records.get("D000001")
    assert record == MeshRecord.model_validate(DESCRIPTOR)
    assert record.resource == "http://id.nlm.nih.gov/mesh/D000001"
    assert record.record_type.endswith("#TopicalDescriptor")
    assert record.identifier == "D000001"
    assert record.label_text == "Calcimycin"
    request = httpx_mock.get_requests()[-1]
    assert request.url.path == "/mesh/D000001.json"


async def test_get_accepts_the_uri_and_suffix_id_forms(client, httpx_mock):
    httpx_mock.add_response(json=DESCRIPTOR)
    httpx_mock.add_response(json=DESCRIPTOR)
    await client.records.get("http://id.nlm.nih.gov/mesh/D000001")
    await client.records.get("D000001.json")
    paths = [r.url.path for r in httpx_mock.get_requests()]
    assert paths == ["/mesh/D000001.json", "/mesh/D000001.json"]


async def test_term_records_read_the_label_from_preflabel(client, httpx_mock):
    httpx_mock.add_response(json=TERM)
    record = await client.records.get("T009957")
    assert record.record_type.endswith("#Term")
    assert record.label_text == "Crohn Disease"


async def test_qualifier_records_parse(client, httpx_mock):
    httpx_mock.add_response(json=QUALIFIER)
    record = await client.records.get("Q000627")
    assert record.record_type.endswith("#Qualifier")
    assert record.label_text == "therapeutic use"


async def test_an_empty_document_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(json={})
    with pytest.raises(NotFoundError, match="no record data"):
        await client.records.get("D999999")


async def test_an_http_404_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(status_code=404, text="not found")
    with pytest.raises(NotFoundError):
        await client.records.get("D999999")


async def test_exists_probes_with_get(client, httpx_mock):
    httpx_mock.add_response(json=DESCRIPTOR)
    httpx_mock.add_response(json={})
    assert await client.records.exists("D000001") is True
    assert await client.records.exists("D999999") is False
    assert [r.method for r in httpx_mock.get_requests()] == ["GET", "GET"]


async def test_an_empty_id_is_rejected(client):
    with pytest.raises(ConfigurationError):
        await client.records.get("  ")
