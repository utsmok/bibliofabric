"""The OAI-PMH side of the arXiv client: second host, no Atom header, parsing."""

from ..conftest import entry, feed


def _identify_answer() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">'
        "<responseDate>2026-11-29T00:00:00Z</responseDate>"
        '<request verb="Identify">https://oaipmh.arxiv.org/oai</request>'
        "<Identify>"
        "<repositoryName>arXiv</repositoryName>"
        "<baseURL>https://oaipmh.arxiv.org/oai</baseURL>"
        "<protocolVersion>2.0</protocolVersion>"
        "<earliestDatestamp>1991-01-01</earliestDatestamp>"
        "<deletedRecord>no</deletedRecord>"
        "<granularity>YYYY-MM-DD</granularity>"
        "<adminEmail>help@arxiv.org</adminEmail>"
        "</Identify>"
        "</OAI-PMH>"
    )


def _record_page() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">'
        "<responseDate>2026-11-29T00:00:00Z</responseDate>"
        '<request verb="ListRecords" metadataPrefix="arXiv"'
        ">https://oaipmh.arxiv.org/oai</request>"
        "<ListRecords>"
        "<record>"
        "<header><identifier>oai:arXiv.org:1706.03762</identifier>"
        "<datestamp>2017-06-12</datestamp>"
        "<setSpec>cs</setSpec></header>"
        '<metadata><arXiv xmlns="http://arxiv.org/OAI/arXiv/">'
        "<id>1706.03762</id><title>Attention Is All You Need</title>"
        "</arXiv></metadata>"
        "</record>"
        '<resumptionToken completeListSize="1" cursor="0"></resumptionToken>'
        "</ListRecords>"
        "</OAI-PMH>"
    )


async def test_oai_hits_the_oai_host_without_the_atom_accept_header(client, httpx_mock):
    httpx_mock.add_response(text=_identify_answer())
    await client.oai.identify()
    request = httpx_mock.get_requests()[-1]
    assert str(request.url) == "https://oaipmh.arxiv.org/oai?verb=Identify"
    assert request.headers["accept"] != "application/atom+xml"
    assert "arxiv" in request.headers["user-agent"].lower()


async def test_identify_through_client_oai_parses_the_answer(client, httpx_mock):
    httpx_mock.add_response(text=_identify_answer())
    answer = await client.oai.identify()
    assert answer.identify is not None
    assert answer.identify.repository_name == "arXiv"
    assert answer.identify.granularity == "YYYY-MM-DD"
    assert answer.response_date is not None


async def test_one_list_records_page_through_client_oai(client, httpx_mock):
    httpx_mock.add_response(text=_record_page())
    page = await client.oai.list_records("arXiv", from_="2026-11-01")
    request = httpx_mock.get_requests()[-1]
    assert request.url.params["verb"] == "ListRecords"
    assert request.url.params["metadataPrefix"] == "arXiv"
    assert request.url.params["from"] == "2026-11-01"
    assert len(page.records) == 1
    record = page.records[0]
    assert record.header is not None
    assert record.header.identifier == "oai:arXiv.org:1706.03762"
    assert record.metadata_prefix == "arXiv"
    assert record.metadata_namespace == "http://arxiv.org/OAI/arXiv/"
    assert page.resumption_token is not None


async def test_the_query_host_client_keeps_the_atom_header(client, httpx_mock):
    """Only the OAI host drops the Atom ``Accept`` header."""
    httpx_mock.add_response(text=feed(entry("1706.03762v1"), total=1))
    await client.query.get("1706.03762v1")
    request = httpx_mock.get_requests()[-1]
    assert request.url.host == "export.arxiv.org"
    assert request.headers["accept"] == "application/atom+xml"
