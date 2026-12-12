"""Talk to the OAPEN OAI-PMH endpoint: identify, formats, records.

Every OAI-PMH verb is wrapped on ``client.oai`` through the shared
harvester; the fixtures are trimmed real responses. OAPEN harvests best with
``metadata_prefix="xoai"``: ``oai_dc`` drops DOIs and ``dc.type``.
"""

from bibliofabric.oapen import OapenClient, OapenWork
from bibliofabric.oapen.dialect import OAPEN_OAI_BASE_URL

from ..conftest import HANDLE, load_xml


def _params(httpx_mock) -> dict[str, str]:
    return dict(httpx_mock.get_requests()[0].url.params)


async def test_oai_targets_the_repository_endpoint(client, httpx_mock):
    httpx_mock.add_response(content=load_xml("oai_identify.xml").encode())
    await client.oai.identify()
    assert str(httpx_mock.get_requests()[0].url) == (
        f"{OAPEN_OAI_BASE_URL}?verb=Identify"
    )


async def test_identify_parses(client, httpx_mock):
    httpx_mock.add_response(content=load_xml("oai_identify.xml").encode())
    answer = await client.oai.identify()
    assert answer.identify.repository_name
    assert answer.identify.base_url == OAPEN_OAI_BASE_URL


async def test_list_records_xoai_parses(client, httpx_mock):
    httpx_mock.add_response(content=load_xml("oai_list_records.xml").encode())
    page = await client.oai.list_records("xoai")
    assert len(page.records) == 2
    live, deleted = page.records
    assert live.header.identifier.endswith(HANDLE)
    assert live.dublin_core is None  # xoai keeps raw metadata for the client parser
    assert live.metadata and "xoai" in live.metadata
    assert deleted.header.deleted is True
    assert _params(httpx_mock)["metadataPrefix"] == "xoai"


async def test_from_oai_builds_the_work(client, httpx_mock):
    httpx_mock.add_response(content=load_xml("oai_list_records.xml").encode())
    page = await client.oai.list_records("xoai")
    work = OapenWork.from_oai(page.records[0])
    assert work.handle == HANDLE
    assert (
        work.title
        == "Chapter Didattica immersiva nell’Ingegneria Agraria. Un caso d’uso nel Laboratorio di Agricoltura Digitale e di Alta Tecnologia"
    )


async def test_get_record_returns_one_record(client, httpx_mock):
    httpx_mock.add_response(content=load_xml("oai_get_record.xml").encode())
    answer = await client.oai.get_record(
        f"oai:library.oapen.org:{HANDLE}", metadata_prefix="xoai"
    )
    work = OapenWork.from_oai(answer.record)
    assert work.handle == HANDLE
    assert work.work_type in {"book", "chapter", None}


async def test_iterate_records_stops_without_token(client, httpx_mock):
    httpx_mock.add_response(content=load_xml("oai_list_records.xml").encode())
    seen = [
        record.header.identifier async for record in client.oai.iterate_records("xoai")
    ]
    assert len(seen) == 2  # one live page, no resumption token


def test_oai_client_mounts_the_default_endpoint():
    assert OAPEN_OAI_BASE_URL == "https://library.oapen.org/oai/request"
    assert OapenClient is not None
