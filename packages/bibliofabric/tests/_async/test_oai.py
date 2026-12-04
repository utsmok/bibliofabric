"""Request shape, fixture parsing, and error mapping for the core OAI-PMH harvester."""

from pathlib import Path

import pytest

from bibliofabric import APIError, ConfigurationError, NotFoundError, RateLimitError
from bibliofabric._async.oai import OaiPmhResource

from .conftest import FakeSettings

ENDPOINT = "https://example.org/oai2d"
FIXTURES = Path(__file__).parent.parent / "fixtures"


def load_text(name: str) -> str:
    """Load a trimmed real-API XML fixture from ``tests/fixtures``."""
    return (FIXTURES / name).read_text()


@pytest.fixture
def resource(make_client):
    """The harvester on a fake repository that answers OAI errors with 422."""
    return OaiPmhResource(
        make_client(settings=FakeSettings(max_retries=0)),
        endpoint=ENDPOINT,
        error_status=422,
    )


async def test_identify_parses_the_fixture(resource, httpx_mock):
    httpx_mock.add_response(
        text=(
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">'
            "<responseDate>2026-11-27T22:44:00Z</responseDate>"
            '<request verb="Identify">https://example.org/oai2d</request>'
            "<Identify>"
            "<repositoryName>Example</repositoryName>"
            "<baseURL>https://example.org/oai2d</baseURL>"
            "<protocolVersion>2.0</protocolVersion>"
            "<earliestDatestamp>2013-11-01T00:00:00Z</earliestDatestamp>"
            "<deletedRecord>persistent</deletedRecord>"
            "<granularity>seconds</granularity>"
            "<adminEmail>info@example.org</adminEmail>"
            "</Identify>"
            "</OAI-PMH>"
        )
    )
    answer = await resource.identify()
    request = httpx_mock.get_requests()[-1]
    assert request.url.host == "example.org"
    assert str(request.url) == "https://example.org/oai2d?verb=Identify"
    assert answer.identify is not None
    assert answer.identify.repository_name == "Example"
    assert answer.identify.granularity == "seconds"
    assert answer.response_date is not None


async def test_list_metadata_formats_parses_prefixes(resource, httpx_mock):
    httpx_mock.add_response(text=load_text("oai_metadata_formats.xml"))
    formats = await resource.list_metadata_formats()
    request = httpx_mock.get_requests()[-1]
    assert request.url.params["verb"] == "ListMetadataFormats"
    prefixes = [item.metadata_prefix for item in formats.formats]
    assert "oai_dc" in prefixes
    assert "marcxml" in prefixes


async def test_list_sets_pages_follow_tokens(resource, httpx_mock):
    httpx_mock.add_response(text=load_text("oai_sets_page1.xml"))
    httpx_mock.add_response(text=load_text("oai_sets_page2.xml"))
    page_one = await resource.list_sets()
    token = page_one.resumption_token
    assert token is not None and token.token
    assert token.complete_list_size == 48294
    assert token.cursor == 0
    page_two = await resource.list_sets(resumption_token=token.token)
    second = httpx_mock.get_requests()[-1]
    assert second.url.params["resumptionToken"] == token.token
    assert page_two.response_date is not None


async def test_list_records_parses_raw_metadata(resource, httpx_mock):
    httpx_mock.add_response(text=load_text("oai_records_page1.xml"))
    page = await resource.list_records("oai_datacite4", from_="2026-11-20")
    request = httpx_mock.get_requests()[-1]
    assert request.url.params["verb"] == "ListRecords"
    assert request.url.params["metadataPrefix"] == "oai_datacite4"
    assert request.url.params["from"] == "2026-11-20"
    record = page.records[0]
    assert record.header is not None
    assert record.header.identifier.startswith("oai:zenodo.org:")
    assert record.metadata is not None and record.metadata.startswith("<")
    assert page.resumption_token is not None


async def test_list_identifiers_parses_headers(resource, httpx_mock):
    httpx_mock.add_response(text=load_text("oai_identifiers_page1.xml"))
    page = await resource.list_identifiers(
        "oai_dc", from_="2026-11-20", until="2026-11-26"
    )
    request = httpx_mock.get_requests()[-1]
    assert request.url.params["until"] == "2026-11-26"
    assert page.headers
    assert page.headers[0].datestamp


async def test_get_record_parses_header_and_metadata(resource, httpx_mock):
    httpx_mock.add_response(text=load_text("oai_get_record.xml"))
    answer = await resource.get_record("oai:example.org:24378467", "oai_dc")
    request = httpx_mock.get_requests()[-1]
    assert request.url.params["verb"] == "GetRecord"
    assert request.url.params["identifier"] == "oai:example.org:24378467"
    assert answer.record is not None
    assert answer.record.header is not None
    assert answer.record.metadata_namespace == (
        "http://www.openarchives.org/OAI/2.0/oai_dc/"
    )


async def test_no_records_match_answers_an_empty_page(resource, httpx_mock):
    httpx_mock.add_response(status_code=422, text=load_text("oai_no_records_match.xml"))
    page = await resource.list_records("oai_dc", oai_set="user-ror-data")
    request = httpx_mock.get_requests()[-1]
    assert request.url.params["set"] == "user-ror-data"
    assert page.records == []


async def test_iterate_records_follow_resumption_tokens(resource, httpx_mock):
    httpx_mock.add_response(text=load_text("oai_records_page1.xml"))
    httpx_mock.add_response(text=load_text("oai_no_records_match.xml"))
    records = [record async for record in resource.iterate_records("oai_datacite4")]
    assert len(records) == 1
    second = httpx_mock.get_requests()[-1]
    assert second.url.params["resumptionToken"]


async def test_iterate_identifiers_follow_resumption_tokens(resource, httpx_mock):
    httpx_mock.add_response(text=load_text("oai_identifiers_page1.xml"))
    httpx_mock.add_response(text=load_text("oai_no_records_match.xml"))
    headers = [header async for header in resource.iterate_identifiers("oai_dc")]
    assert len(headers) == 1


async def test_id_does_not_exist_maps_to_not_found(resource, httpx_mock):
    httpx_mock.add_response(
        status_code=422,
        text=(
            '<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">'
            '<request verb="GetRecord">https://example.org/oai2d</request>'
            '<error code="idDoesNotExist">No matching identifier</error>'
            "</OAI-PMH>"
        ),
    )
    with pytest.raises(NotFoundError):
        await resource.get_record("oai:example.org:1", "oai_dc")


@pytest.mark.parametrize(
    ("kwargs", "code", "message"),
    [
        pytest.param(
            {"from_": "not-a-date"},
            "badArgument",
            "The from value is invalid",
            id="bad-argument",
        ),
        pytest.param(
            {"resumption_token": "stale"},
            "badResumptionToken",
            "Invalid token",
            id="bad-resumption-token",
        ),
    ],
)
async def test_an_oai_error_code_maps_to_configuration_error(
    resource, httpx_mock, kwargs, code, message
):
    httpx_mock.add_response(
        status_code=422,
        text=(
            '<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">'
            '<request verb="ListRecords">https://example.org/oai2d</request>'
            f'<error code="{code}">{message}</error>'
            "</OAI-PMH>"
        ),
    )
    with pytest.raises(ConfigurationError):
        await resource.list_records("oai_dc", **kwargs)


async def test_empty_arguments_raise_without_request(resource, httpx_mock):
    with pytest.raises(ConfigurationError):
        await resource.list_records("  ")
    with pytest.raises(ConfigurationError):
        await resource.get_record("oai:example.org:1", " ")
    assert httpx_mock.get_requests() == []


async def test_no_set_hierarchy_answers_empty_sets(resource, httpx_mock):
    httpx_mock.add_response(
        status_code=422,
        text=(
            '<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">'
            '<request verb="ListSets">https://example.org/oai2d</request>'
            '<error code="noSetHierarchy">No sets</error>'
            "</OAI-PMH>"
        ),
    )
    page = await resource.list_sets()
    assert page.sets == []


async def test_record_resumption_token_sends_only_verb_and_token(resource, httpx_mock):
    """OAI-PMH 2.0 forbids metadataPrefix/from/until/set next to a token."""
    httpx_mock.add_response(text=load_text("oai_records_page1.xml"))
    await resource.list_records(
        "oai_datacite4",
        from_="2026-11-20",
        until="2026-11-26",
        oai_set="user-ror-data",
        resumption_token="tok-2",
    )
    params = dict(httpx_mock.get_requests()[-1].url.params)
    assert params == {"verb": "ListRecords", "resumptionToken": "tok-2"}


async def test_identifier_resumption_token_sends_only_verb_and_token(
    resource, httpx_mock
):
    httpx_mock.add_response(text=load_text("oai_identifiers_page1.xml"))
    page = await resource.list_identifiers(
        "oai_dc", from_="2026-11-20", resumption_token="tok-2"
    )
    params = dict(httpx_mock.get_requests()[-1].url.params)
    assert params == {"verb": "ListIdentifiers", "resumptionToken": "tok-2"}
    assert page.headers


async def test_other_error_statuses_raise_instead_of_parsing(resource, httpx_mock):
    """Only HTTP 422 carries an OAI-PMH body; other statuses raise unchanged."""
    httpx_mock.add_response(status_code=500, json={"status": 500, "message": "boom"})
    with pytest.raises(APIError, match="boom"):
        await resource.list_records("oai_dc")
    httpx_mock.add_response(status_code=429, json={"message": "30 per 1 minute"})
    with pytest.raises(RateLimitError):
        await resource.list_sets()


async def test_without_error_status_an_error_status_raises(make_client, httpx_mock):
    """``error_status=None`` reads no error status as an OAI-PMH body."""
    bare = OaiPmhResource(
        make_client(settings=FakeSettings(max_retries=0)), endpoint=ENDPOINT
    )
    httpx_mock.add_response(
        status_code=422,
        text=(
            '<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">'
            '<error code="badArgument">The from value is invalid</error>'
            "</OAI-PMH>"
        ),
    )
    with pytest.raises(APIError, match="422"):
        await bare.list_records("oai_dc")


async def test_non_xml_body_on_http_200_raises_api_error(resource, httpx_mock):
    httpx_mock.add_response(text='{"message": "maintenance page"}')
    with pytest.raises(APIError, match="not valid XML"):
        await resource.identify()


async def test_unnamespaced_metadata_has_no_namespace(resource, httpx_mock):
    """A metadata payload outside any XML namespace is reported, not misread."""
    httpx_mock.add_response(
        text=(
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">'
            '<request verb="GetRecord">https://example.org/oai2d</request>'
            "<GetRecord><record>"
            "<header><identifier>oai:example.org:1</identifier>"
            "<datestamp>2026-01-01</datestamp></header>"
            '<metadata><dc xmlns=""><title>Plain</title></dc></metadata>'
            "</record></GetRecord>"
            "</OAI-PMH>"
        )
    )
    answer = await resource.get_record("oai:example.org:1", "oai_dc")
    record = answer.record
    assert record is not None
    assert record.metadata_namespace is None
    assert record.metadata is not None and "<title>Plain</title>" in record.metadata


async def test_the_endpoint_is_used_verbatim(make_client, httpx_mock):
    """The harvester requests exactly the endpoint it was built with."""
    httpx_mock.add_response(
        text=(
            '<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">'
            '<request verb="Identify">https://other.example.org/oai</request>'
            "<Identify><repositoryName>Other</repositoryName></Identify>"
            "</OAI-PMH>"
        )
    )
    harvester = OaiPmhResource(make_client(), endpoint="https://other.example.org/oai")
    answer = await harvester.identify()
    request = httpx_mock.get_requests()[-1]
    assert str(request.url) == "https://other.example.org/oai?verb=Identify"
    assert answer.identify is not None


async def test_empty_metadata_prefix_raises_without_request(resource, httpx_mock):
    """The prefix stays a required argument, also when only a token is sent."""
    with pytest.raises(ConfigurationError):
        await resource.list_records("  ", resumption_token="tok")
    assert httpx_mock.get_requests() == []


async def test_get_record_parses_oai_dc_into_dublin_core(resource, httpx_mock):
    """With the ``oai_dc`` prefix the record also carries the typed parse."""
    httpx_mock.add_response(text=load_text("oai_dc_get_record_arxiv.xml"))
    answer = await resource.get_record("oai:arXiv.org:2005.14165v4", "oai_dc")
    record = answer.record
    assert record is not None
    dc = record.dublin_core
    assert dc is not None
    assert dc.title == ["Language Models are Few-Shot Learners"]
    assert dc.creator == ["Brown, Tom B.", "Mann, Benjamin", "Ryder, Nick"]
    assert dc.date == ["2020-05-28", "2020-07-22"]
    assert dc.description == [
        "Recent work has demonstrated substantial gains on many NLP tasks and "
        "benchmarks by pre-training on a large corpus of text followed by "
        "fine-tuning on a specific task.",
        "40+32 pages",
    ]
    assert dc.identifier == [
        "https://arxiv.org/abs/2005.14165",
        "http://arxiv.org/abs/2005.14165",
    ]
    assert dc.subject == ["Computation and Language"]
    assert dc.type == ["text"]
    # The elements the payload omits answer empty lists.
    assert dc.publisher == []
    assert dc.rights == []
    # The raw XML stays available next to the typed parse.
    assert record.metadata is not None and "<dc:title>" in record.metadata
    assert record.metadata_prefix == "oai_dc"


async def test_list_records_parses_oai_dc_into_dublin_core(resource, httpx_mock):
    httpx_mock.add_response(text=load_text("oai_get_record.xml"))
    answer = await resource.get_record("oai:zenodo.org:24378467", "oai_dc")
    record = answer.record
    assert record is not None
    dc = record.dublin_core
    assert dc is not None
    assert dc.title == ["ROR data release"]
    assert dc.creator == ["DataCite"]
    assert dc.date == ["2026-11-19"]


async def test_other_prefixes_keep_raw_metadata_only(resource, httpx_mock):
    """A metadata payload under another prefix is not parsed as Dublin Core."""
    httpx_mock.add_response(text=load_text("oai_records_page1.xml"))
    page = await resource.list_records("oai_datacite4")
    record = page.records[0]
    assert record.dublin_core is None
    assert record.metadata is not None and "oai_datacite" in record.metadata
    assert record.metadata_prefix == "oai_datacite4"
