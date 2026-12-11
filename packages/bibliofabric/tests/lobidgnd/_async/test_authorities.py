"""Record lookup, identifier normalization, batching, and JSONL download."""

from pathlib import Path

import pytest

from bibliofabric import ConfigurationError
from bibliofabric.lobidgnd import GndResource, iter_gnd_jsonl

from ..conftest import load_fixture


async def test_get_reads_the_id_json_route(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("resource_person.json"))

    record = await client.authorities.get("118540238")

    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/gnd/118540238.json"
    assert record.gnd_identifier == "118540238"
    assert record.preferred_name == "Goethe, Johann Wolfgang von"
    assert record.date_of_birth == ["1749-08-28"]
    assert record.place_of_birth[0].label == "Frankfurt am Main"
    assert record.same_as[0].collection.abbr == "LC"
    assert record.depiction[0].thumbnail.startswith("https://")


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ("118540238", "/gnd/118540238.json"),
        ("4074335-4", "/gnd/4074335-4.json"),
        ("https://d-nb.info/gnd/118540238", "/gnd/118540238.json"),
        ("https://lobid.org/gnd/4074335-4.json", "/gnd/4074335-4.json"),
    ],
)
async def test_get_normalizes_id_forms(httpx_mock, client, given, expected):
    httpx_mock.add_response(json=load_fixture("resource_place.json"))
    await client.authorities.get(given)
    assert httpx_mock.get_requests()[0].url.path == expected


async def test_get_place_record_with_geometry(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("resource_place.json"))
    record = await client.authorities.get("4074335-4")
    assert record.has_geometry[0].as_wkt[0].startswith("Point (")
    assert record.homepage[0].id == "https://www.london.gov.uk"
    assert "PlaceOrGeographicName" in record.type


async def test_batch_get_ors_the_identifiers(httpx_mock, client):
    envelope = {
        "@context": "https://lobid.org/gnd/context.jsonld",
        "totalItems": 2,
        "member": [
            load_fixture("resource_person.json"),
            load_fixture("resource_place.json"),
        ],
    }
    httpx_mock.add_response(json=envelope)

    result = await client.authorities.batch_get(
        ["118540238", "4074335-4"], field="gnd_identifier"
    )

    request = httpx_mock.get_requests()[0]
    assert request.url.params["q"] == "gndIdentifier:(118540238 OR 4074335-4)"
    assert request.url.params["size"] == "2"
    assert set(result) == {"118540238", "4074335-4"}
    assert isinstance(result["118540238"], GndResource)


async def test_exists_is_unsupported(client):
    with pytest.raises(ConfigurationError):
        await client.authorities.exists("118540238")


async def test_download_jsonl_writes_lines(tmp_path, httpx_mock, client):
    lines = (Path(__file__).parents[1] / "fixtures" / "countries.jsonl").read_text()
    httpx_mock.add_response(
        text=lines, headers={"content-type": "application/x-jsonlines"}
    )

    dest = tmp_path / "nested" / "countries.jsonl"
    result = await client.authorities.download_jsonl(dest, query="type:Country")

    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/gnd/search"
    assert request.url.params["format"] == "jsonl"
    assert request.url.params["q"] == "type:Country"
    assert result == dest
    records = list(iter_gnd_jsonl(dest))
    assert len(records) == 2
    assert records[0].gnd_identifier == "4068430-1"
    assert records[0].preferred_name == "Ägypten (Altertum)"


async def test_iter_gnd_jsonl_rejects_broken_lines(tmp_path):
    bad = tmp_path / "broken.jsonl"
    bad.write_text("{not json}\n")
    with pytest.raises(Exception) as error:
        list(iter_gnd_jsonl(bad))
    assert "not valid JSON" in str(error.value)


async def test_download_jsonl_without_a_query_raises(client, tmp_path):
    """The no-query download would stream the whole GND corpus."""
    with pytest.raises(ConfigurationError, match="all_records=True"):
        await client.authorities.download_jsonl(tmp_path / "all.jsonl")


async def test_download_jsonl_all_records_needs_no_query(tmp_path, httpx_mock, client):
    httpx_mock.add_response(
        text="", headers={"content-type": "application/x-jsonlines"}
    )
    result = await client.authorities.download_jsonl(
        tmp_path / "all.jsonl", all_records=True
    )
    request = httpx_mock.get_requests()[0]
    assert request.url.params["format"] == "jsonl"
    assert "q" not in request.url.params
    assert result == tmp_path / "all.jsonl"


async def test_an_empty_id_raises_configuration_error(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="non-empty id"):
        await client.authorities.get("")
    assert httpx_mock.get_requests() == []
