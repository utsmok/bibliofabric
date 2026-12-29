"""The OAI-PMH provider through the shared harvester: endpoint, verbs, errors."""

import pytest

from bibliofabric import ConfigurationError, NotFoundError

from ..conftest import OAI, OAI_ROUTE, load_fixture


def params(httpx_mock) -> dict[str, str]:
    return dict(httpx_mock.get_requests()[0].url.params)


async def test_oai_targets_the_provider_with_the_verb_in_the_query(client, httpx_mock):
    httpx_mock.add_response(
        content=load_fixture("oai_identify.xml").encode(), url=OAI_ROUTE
    )
    answer = await client.oai.identify()
    assert str(httpx_mock.get_requests()[0].url) == f"{OAI}?verb=Identify"
    assert answer.identify.repository_name.startswith("PANGAEA")
    assert answer.identify.base_url == OAI
    assert answer.identify.earliest_datestamp == "2015-01-01T00:00:00Z"


async def test_the_provider_offers_eight_prefixes_and_the_citable_set(
    client, httpx_mock
):
    httpx_mock.add_response(
        content=load_fixture("oai_list_metadata_formats.xml").encode(), url=OAI_ROUTE
    )
    formats = await client.oai.list_metadata_formats()
    assert [f.metadata_prefix for f in formats.formats] == [
        "oai_dc",
        "pan_md",
        "dif",
        "iso19139",
        "iso19139.iodp",
        "datacite3",
        "datacite4",
        "dara4",
    ]
    httpx_mock.add_response(
        content=load_fixture("oai_list_sets.xml").encode(), url=OAI_ROUTE
    )
    sets = await client.oai.list_sets()
    assert "citable" in {s.set_spec for s in sets.sets}
    assert "query~BASE64" in {s.set_spec for s in sets.sets}


async def test_get_record_pan_md_carries_the_moratorium_date(client, httpx_mock):
    httpx_mock.add_response(
        content=load_fixture("oai_get_record_pan_md_moratorium.xml").encode(),
        url=OAI_ROUTE,
    )
    answer = await client.oai.get_record(
        "oai:pangaea.de:doi:10.1594/PANGAEA.996035", metadata_prefix="pan_md"
    )
    assert params(httpx_mock)["metadataPrefix"] == "pan_md"
    assert answer.record.metadata is not None
    assert 'key="moratoriumUntil" value="2027-01-31"' in answer.record.metadata
    assert "citable" in answer.record.header.set_spec


async def test_oai_errors_arrive_with_http_200(client, httpx_mock):
    httpx_mock.add_response(
        content=load_fixture("oai_error_bad_verb.xml").encode(),
        status_code=200,
        headers={"Content-Type": "text/xml"},
        url=OAI_ROUTE,
    )
    with pytest.raises(ConfigurationError, match="badVerb"):
        await client.oai.list_sets()
    httpx_mock.add_response(
        content=load_fixture("oai_error_id_does_not_exist.xml").encode(),
        status_code=200,
        url=OAI_ROUTE,
    )
    with pytest.raises(NotFoundError, match="idDoesNotExist"):
        await client.oai.get_record("oai:pangaea.de:doi:10.1594/PANGAEA.999999")


async def test_list_records_and_identifiers_read_pages(client, httpx_mock):
    httpx_mock.add_response(
        content=load_fixture("oai_list_records_oai_dc.xml").encode(), url=OAI_ROUTE
    )
    page = await client.oai.list_records("oai_dc", oai_set="citable")
    assert params(httpx_mock) == {
        "verb": "ListRecords",
        "metadataPrefix": "oai_dc",
        "set": "citable",
    }
    assert len(page.records) == 2
    assert page.resumption_token is not None
    assert page.resumption_token.token == "x4kiapym4nzsl4hkkqoxuenwgbm7yr4d"
    httpx_mock.add_response(
        content=load_fixture("oai_list_identifiers.xml").encode(), url=OAI_ROUTE
    )
    identifiers = await client.oai.list_identifiers("oai_dc", oai_set="citable")
    assert [h.identifier for h in identifiers.headers] == [
        "oai:pangaea.de:doi:10.1594/PANGAEA.66871",
        "oai:pangaea.de:doi:10.1594/PANGAEA.472208",
        "oai:pangaea.de:doi:10.1594/PANGAEA.472241",
    ]
