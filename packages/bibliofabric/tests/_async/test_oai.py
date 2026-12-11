"""Request shape, fixture parsing, and error mapping for the core OAI-PMH harvester."""

import logging
from pathlib import Path
from xml.etree import ElementTree

import pytest

from bibliofabric import (
    APIError,
    BadResumptionTokenError,
    ConfigurationError,
    NotFoundError,
    OaiRequestError,
    RateLimitError,
)
from bibliofabric._async.oai import OaiPmhResource
from bibliofabric.oai import OaiResumptionToken
from bibliofabric.oai_cerif import (
    CerifFunding,
    CerifIdentifier,
    CerifLocalizedString,
    CerifOrgUnit,
    CerifPerson,
    CerifProduct,
    CerifPublication,
)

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
            {"metadata_prefix": "midi"},
            "cannotDisseminateFormat",
            "The prefix is not supported",
            id="cannot-disseminate-format",
        ),
    ],
)
async def test_an_oai_error_code_maps_to_configuration_error(
    resource, httpx_mock, kwargs, code, message
):
    httpx_mock.add_response(status_code=422, text=error_body(code, message))
    with pytest.raises(ConfigurationError):
        await resource.list_records(**{"metadata_prefix": "oai_dc", **kwargs})


def error_body(code: str, message: str) -> str:
    """One OAI-PMH answer that carries only an error element."""
    return (
        '<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">'
        '<request verb="ListRecords">https://example.org/oai2d</request>'
        f'<error code="{code}">{message}</error>'
        "</OAI-PMH>"
    )


def records_body(*identifiers: str, token: str | None = None) -> str:
    """One ``ListRecords`` answer with the given identifiers and token."""
    records = "".join(
        "<record><header>"
        f"<identifier>{identifier}</identifier>"
        "<datestamp>2026-01-01</datestamp>"
        "</header></record>"
        for identifier in identifiers
    )
    tail = f"<resumptionToken>{token}</resumptionToken>" if token else ""
    return (
        '<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">'
        "<responseDate>2026-12-11T00:00:00Z</responseDate>"
        '<request verb="ListRecords">https://example.org/oai2d</request>'
        f"<ListRecords>{records}{tail}</ListRecords></OAI-PMH>"
    )


async def test_bad_verb_maps_to_configuration_error():
    """``badVerb`` cannot come from a fixed-verb method, so map the answer directly."""
    root = ElementTree.fromstring(error_body("badVerb", "Illegal verb"))
    with pytest.raises(ConfigurationError):
        OaiPmhResource._raise_for_error(root)


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        pytest.param("badResumptionToken", BadResumptionTokenError, id="restartable"),
        pytest.param("notARealCode", OaiRequestError, id="unknown-code"),
    ],
)
async def test_other_oai_errors_raise_oai_request_error(
    resource, httpx_mock, code, expected
):
    httpx_mock.add_response(status_code=422, text=error_body(code, "Invalid token"))
    with pytest.raises(OaiRequestError) as caught:
        await resource.list_records("oai_dc", resumption_token="stale")
    assert type(caught.value) is expected
    assert caught.value.code == code
    assert caught.value.oai_message == "Invalid token"


async def test_iterate_pages_raises_bad_resumption_token_for_a_restart(
    resource, httpx_mock
):
    """A rejected token raises so the caller can restart the set from scratch."""
    httpx_mock.add_response(
        status_code=422, text=error_body("badResumptionToken", "Token expired")
    )
    with pytest.raises(BadResumptionTokenError):
        await anext(
            resource.iterate_pages("ListIdentifiers", resumption_token="expired")
        )


async def test_iterate_pages_yields_records_with_token_attributes(resource, httpx_mock):
    httpx_mock.add_response(text=load_text("oai_records_page1.xml"))
    httpx_mock.add_response(text=load_text("oai_no_records_match.xml"))
    pages = [
        page
        async for page in resource.iterate_pages(
            "ListRecords", metadata_prefix="oai_datacite4"
        )
    ]
    assert len(pages) == 2
    first = pages[0]
    assert len(first.records) == 1
    assert first.error is None
    assert first.response_date is not None
    assert first.headers == [] and first.sets == []
    assert first.resumption_token is not None
    assert first.resumption_token.cursor == 0
    assert first.resumption_token.complete_list_size == 92554
    assert pages[1].records == []
    assert pages[1].error is not None
    assert pages[1].error.code == "noRecordsMatch"


@pytest.mark.parametrize(
    "token",
    [
        pytest.param("tok-0", id="string"),
        pytest.param(OaiResumptionToken(token="tok-0"), id="model"),
    ],
)
async def test_iterate_pages_resumes_from_a_token(resource, httpx_mock, token):
    httpx_mock.add_response(text=load_text("oai_identifiers_page1.xml"))
    httpx_mock.add_response(text=load_text("oai_no_records_match.xml"))
    pages = [
        page
        async for page in resource.iterate_pages(
            "ListIdentifiers", resumption_token=token
        )
    ]
    request = httpx_mock.get_requests()[0]
    assert dict(request.url.params) == {
        "verb": "ListIdentifiers",
        "resumptionToken": "tok-0",
    }
    assert pages[0].headers


async def test_iterate_pages_include_raw_serializes_records(resource, httpx_mock):
    httpx_mock.add_response(text=load_text("oai_records_page1.xml"))
    page = await anext(
        resource.iterate_pages(
            "ListRecords", metadata_prefix="oai_datacite4", include_raw=True
        )
    )
    assert len(page.raw_records) == len(page.records) == 1
    assert "oai:zenodo.org:23669037" in page.raw_records[0]


async def test_include_raw_keeps_other_verbs_empty(resource, httpx_mock):
    httpx_mock.add_response(text=load_text("oai_identifiers_page1.xml"))
    page = await anext(resource.iterate_pages("ListIdentifiers", include_raw=True))
    assert page.raw_records == []
    assert page.headers


async def test_iterate_pages_limit_stops_fetching(resource, httpx_mock):
    httpx_mock.add_response(text=load_text("oai_records_page1.xml"))
    pages = [
        page
        async for page in resource.iterate_pages(
            "ListRecords", metadata_prefix="oai_datacite4", limit=1
        )
    ]
    assert len(pages) == 1
    assert len(httpx_mock.get_requests()) == 1


async def test_iterate_pages_stops_on_a_repeated_token(resource, httpx_mock):
    """A repository that repeats the token it was given ends the walk."""
    body = (
        '<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">'
        "<responseDate>2026-12-11T00:00:00Z</responseDate>"
        '<request verb="ListSets">https://example.org/oai2d</request>'
        "<ListSets>"
        "<set><setSpec>a</setSpec><setName>A</setName></set>"
        '<resumptionToken cursor="50" completeListSize="100">again</resumptionToken>'
        "</ListSets></OAI-PMH>"
    )
    httpx_mock.add_response(text=body)
    httpx_mock.add_response(text=body)
    pages = [page async for page in resource.iterate_pages("ListSets")]
    assert len(pages) == 2
    assert len(httpx_mock.get_requests()) == 2
    assert pages[0].sets[0].set_spec == "a"


async def test_iterate_pages_rejects_other_verbs_and_bad_limits(resource, httpx_mock):
    with pytest.raises(ConfigurationError):
        await anext(resource.iterate_pages("GetRecord"))
    with pytest.raises(ConfigurationError):
        await anext(resource.iterate_pages("ListRecords", limit=-1))
    assert [page async for page in resource.iterate_pages("ListRecords", limit=0)] == []
    assert httpx_mock.get_requests() == []


async def test_iterate_records_limit_stops_mid_page(resource, httpx_mock):
    httpx_mock.add_response(text=records_body("oai:a:1", "oai:a:2", token="next"))
    records = [record async for record in resource.iterate_records(limit=1)]
    assert [record.header.identifier for record in records] == ["oai:a:1"]
    assert len(httpx_mock.get_requests()) == 1


async def test_iterate_identifiers_limit_stops_mid_page(resource, httpx_mock):
    httpx_mock.add_response(text=load_text("oai_identifiers_page1.xml"))
    httpx_mock.add_response(text=load_text("oai_no_records_match.xml"))
    headers = [header async for header in resource.iterate_identifiers(limit=3)]
    assert len(headers) == 1
    assert len(httpx_mock.get_requests()) == 2


async def test_iterate_records_limit_zero_or_negative_requests_nothing(
    resource, httpx_mock
):
    assert [record async for record in resource.iterate_records(limit=0)] == []
    with pytest.raises(ConfigurationError):
        [record async for record in resource.iterate_records(limit=-1)]
    assert httpx_mock.get_requests() == []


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


async def test_iterate_pages_list_sets_sends_no_metadata_prefix(resource, httpx_mock):
    """ListSets carries only ``verb`` (OAI-PMH 2.0 section 4.6)."""
    httpx_mock.add_response(text=load_text("oai_sets_page1.xml"))
    pages = [page async for page in resource.iterate_pages("ListSets", limit=1)]
    assert len(pages) == 1
    assert dict(httpx_mock.get_requests()[0].url.params) == {"verb": "ListSets"}


async def test_iterate_pages_list_sets_rejects_scoping_arguments(resource):
    for kwargs in ({"from_": "2026-01-01"}, {"until": "2026-01-01"}, {"oai_set": "a"}):
        with pytest.raises(ConfigurationError, match="ListSets takes no"):
            await anext(resource.iterate_pages("ListSets", **kwargs))


async def test_list_sets_sends_no_metadata_prefix(resource, httpx_mock):
    httpx_mock.add_response(text=load_text("oai_sets_page1.xml"))
    await resource.list_sets()
    assert dict(httpx_mock.get_requests()[0].url.params) == {"verb": "ListSets"}


async def test_a_blank_resumption_token_ends_the_walk_without_a_request(
    resource, httpx_mock
):
    """An empty token means the chain is complete; nothing is sent."""
    pages = [
        page
        async for page in resource.iterate_pages(
            "ListSets", resumption_token=OaiResumptionToken(token="")
        )
    ]
    assert pages == []
    assert httpx_mock.get_requests() == []


async def test_a_blank_resumption_token_requests_the_first_page(resource, httpx_mock):
    httpx_mock.add_response(text=load_text("oai_sets_page1.xml"))
    answer = await resource.list_sets(resumption_token="  ")
    assert dict(httpx_mock.get_requests()[0].url.params) == {"verb": "ListSets"}
    assert answer.sets


def _sets_page(token: str | None) -> str:
    token_xml = (
        f"<resumptionToken>{token}</resumptionToken>" if token is not None else ""
    )
    return (
        '<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">'
        "<responseDate>2026-12-11T00:00:00Z</responseDate>"
        '<request verb="ListSets">https://example.org/oai2d</request>'
        "<ListSets>"
        "<set><setSpec>a</setSpec><setName>A</setName></set>"
        f"{token_xml}</ListSets></OAI-PMH>"
    )


async def test_iterate_pages_stops_on_a_multi_page_token_cycle(
    resource, httpx_mock, caplog
):
    """A repository that cycles A -> B -> A ends the walk instead of looping."""
    for token in ("B", "A", "A"):
        httpx_mock.add_response(text=_sets_page(token))
    with caplog.at_level(logging.WARNING, logger="bibliofabric._async.oai"):
        pages = [page async for page in resource.iterate_pages("ListSets")]
    assert len(pages) == 3
    assert len(httpx_mock.get_requests()) == 3
    assert "repeated resumption token" in caplog.records[-1].message


async def test_an_error_without_a_code_attribute_raises(resource, httpx_mock):
    """An ``error`` element with no ``code`` still raises, with the message."""
    httpx_mock.add_response(
        text=(
            '<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">'
            "<responseDate>2026-12-11T00:00:00Z</responseDate>"
            '<request verb="ListSets">https://example.org/oai2d</request>'
            "<error>Repository overloaded, try again later.</error>"
            "</OAI-PMH>"
        )
    )
    with pytest.raises(OaiRequestError, match="Repository overloaded") as info:
        await resource.list_sets()
    assert info.value.code == ""
    assert info.value.response is not None


async def test_oai_errors_carry_the_http_call(resource, httpx_mock):
    httpx_mock.add_response(
        status_code=422,
        text=(
            '<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">'
            '<request verb="ListSets">https://example.org/oai2d</request>'
            '<error code="idDoesNotExist">no such set</error>'
            "</OAI-PMH>"
        ),
    )
    with pytest.raises(NotFoundError) as info:
        await resource.list_sets()
    assert info.value.response is not None
    assert info.value.response.status_code == 422
    assert info.value.request is not None
    assert info.value.request.url.params["verb"] == "ListSets"


# --- CERIF payloads under ``oai_cerif_openaire`` -----------------------


async def test_list_records_parses_cerif_publication(resource, httpx_mock):
    httpx_mock.add_response(text=load_text("oai_cerif_publications_journal.xml"))
    page = await resource.list_records(
        "oai_cerif_openaire", oai_set="publications:year2024"
    )
    record = page.records[0]
    assert record.metadata_prefix == "oai_cerif_openaire"
    pub = record.cerif
    assert isinstance(pub, CerifPublication)
    assert pub.type == "http://purl.org/coar/resource_type/c_6501"
    assert pub.language == "en"
    assert pub.titles[0] == CerifLocalizedString(
        lang="en", value="More than mundane matters"
    )
    assert (
        pub.subtitles[0].value
        == "an exploration of how schools organize professional learning teams"
    )
    assert pub.published_in is not None
    assert pub.published_in.type == "http://purl.org/coar/resource_type/c_0640"
    assert (
        pub.published_in.titles[0].value
        == "International journal of leadership in education"
    )
    assert pub.publication_date == "2024-01-02"
    assert (pub.volume, pub.issue, pub.start_page, pub.end_page) == (
        "27",
        "1",
        "1",
        "20",
    )
    assert pub.doi == "10.1080/13603124.2020.1790668"
    assert pub.issns == ["1360-3124", "1464-5092"]
    assert (
        pub.url
        == "https://research.utwente.nl/en/publications/ab47c73e-9350-4de5-8b8d-56de0e8b6a9b"
    )
    first_author = pub.authors[0]
    assert first_author.person is not None
    assert first_author.person.name.family_names == "Wolthuis"
    assert first_author.person.name.first_names == "Fenna"
    assert first_author.affiliations[0].acronym == "RUG"
    assert pub.publishers[0].org_unit.names[0].value == "Routledge"
    assert pub.licenses == ["cc_by_nc_nd"]
    assert pub.status == ["published"]
    assert pub.access_right == "http://purl.org/coar/access_right/c_abf2"
    funding = pub.originates_from[0]
    assert isinstance(funding, CerifFunding)
    assert "specific grant" in funding.descriptions[0].value
    assert "<ns1:Publication" in record.metadata


async def test_get_record_parses_cerif_publication(resource, httpx_mock):
    record_el = load_text("oai_cerif_publications_journal.xml")
    record = record_el[
        record_el.index("<record>") : record_el.index("</record>") + len("</record>")
    ]
    httpx_mock.add_response(
        text=(
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">'
            "<responseDate>2026-12-11T21:00:00Z</responseDate>"
            '<request metadataPrefix="oai_cerif_openaire" verb="GetRecord">'
            "https://example.org/oai2d</request>"
            f"<GetRecord>{record}</GetRecord></OAI-PMH>"
        )
    )
    answer = await resource.get_record(
        "oai:ris.utwente.nl:publications/ab47c73e", "oai_cerif_openaire"
    )
    pub = answer.record.cerif
    assert isinstance(pub, CerifPublication)
    assert pub.doi == "10.1080/13603124.2020.1790668"


async def test_list_records_parses_cerif_person(resource, httpx_mock):
    httpx_mock.add_response(text=load_text("oai_cerif_persons.xml"))
    page = await resource.list_records(
        "oai_cerif_openaire", oai_set="openaire_cris_persons"
    )
    person = page.records[0].cerif
    assert isinstance(person, CerifPerson)
    assert person.id == "openaire_cris_persons/e44967b7-fe0e-494d-ae2a-3bdf77b72ba5"
    assert person.name is not None
    assert person.name.family_names == "Garcia Alba"
    assert person.name.first_names == "Laura"


async def test_list_records_parses_cerif_org_unit(resource, httpx_mock):
    httpx_mock.add_response(text=load_text("oai_cerif_orgunits.xml"))
    page = await resource.list_records(
        "oai_cerif_openaire", oai_set="openaire_cris_orgunits"
    )
    org_unit = page.records[0].cerif
    assert isinstance(org_unit, CerifOrgUnit)
    assert org_unit.type == "university"
    assert org_unit.acronym == "University of Twente"
    assert org_unit.names[0].value == "University of Twente"
    assert len(org_unit.identifiers) == 10
    assert org_unit.identifiers[0] == CerifIdentifier(
        type="Scopus affiliation ID", value="60020599"
    )
    faculty = page.records[1].cerif
    assert isinstance(faculty, CerifOrgUnit)
    assert faculty.part_of is not None
    assert faculty.part_of.names[0].value == "University of Twente"


async def test_list_records_parses_cerif_product(resource, httpx_mock):
    httpx_mock.add_response(text=load_text("oai_cerif_products.xml"))
    page = await resource.list_records(
        "oai_cerif_openaire", oai_set="openaire_cris_products"
    )
    product = page.records[0].cerif
    assert isinstance(product, CerifProduct)
    assert product.type == "http://purl.org/coar/resource_type/c_7ad9"
    assert product.names[0] == CerifLocalizedString(
        lang="nl", value="Waarom de politie geen hoger opgeleiden kan vasthouden"
    )
    creator = product.creators[0]
    assert creator.person is not None
    assert creator.person.name.family_names == "Meershoek"
    assert creator.affiliations[0].names[0].value == "Public Administration"
    assert product.publishers[0].org_unit.names[0].value == "NRC"
    assert product.access_right == "http://purl.org/coar/access_right/c_abf2"


async def test_iterate_pages_follows_cerif_resumption_tokens(resource, httpx_mock):
    httpx_mock.add_response(text=load_text("oai_cerif_publications_page1.xml"))
    httpx_mock.add_response(text=load_text("oai_cerif_publications_page2.xml"))
    pages = [
        page
        async for page in resource.iterate_pages(
            "ListRecords",
            metadata_prefix="oai_cerif_openaire",
            oai_set="openaire_cris_publications",
            limit=4,
            include_raw=True,
        )
    ]
    assert len(pages) == 2
    assert all(
        isinstance(record.cerif, CerifPublication)
        for page in pages
        for record in page.records
    )
    assert pages[0].resumption_token.complete_list_size == 168494
    assert pages[0].resumption_token.cursor == 0
    assert pages[1].resumption_token.cursor == 100
    assert "<ns1:Publication" in pages[0].raw_records[0]
    second_request = httpx_mock.get_requests()[1]
    assert dict(second_request.url.params) == {
        "verb": "ListRecords",
        "resumptionToken": pages[0].resumption_token.token,
    }


async def test_cerif_unknown_elements_are_tolerated(resource, httpx_mock):
    """An element outside the profile does not fail the record parse."""
    payload = load_text("oai_cerif_persons.xml").replace(
        "</cerif:PersonName>",
        "</cerif:PersonName><cerif:CrystalBall>42</cerif:CrystalBall>",
        1,
    )
    httpx_mock.add_response(text=payload)
    page = await resource.list_records("oai_cerif_openaire")
    person = page.records[0].cerif
    assert isinstance(person, CerifPerson)
    assert person.name.family_names == "Garcia Alba"


async def test_a_cerif_payload_without_a_model_stays_raw(resource, httpx_mock):
    """An entity type bibliofabric does not model answers a raw record."""
    httpx_mock.add_response(
        text=(
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/" '
            'xmlns:cerif="https://www.openaire.eu/cerif-profile/1.1/">'
            "<responseDate>2026-12-11T21:00:00Z</responseDate>"
            '<request metadataPrefix="oai_cerif_openaire" verb="GetRecord">'
            "https://example.org/oai2d</request>"
            "<GetRecord><record>"
            "<header><identifier>oai:example.org:1</identifier>"
            "<datestamp>2026-12-11</datestamp></header>"
            '<metadata><cerif:Equipment id="e1">'
            '<cerif:Name xml:lang="en">Microscope</cerif:Name>'
            "</cerif:Equipment></metadata>"
            "</record></GetRecord></OAI-PMH>"
        )
    )
    answer = await resource.get_record("oai:example.org:1", "oai_cerif_openaire")
    record = answer.record
    assert record.cerif is None
    assert record.metadata_namespace == "https://www.openaire.eu/cerif-profile/1.1/"
    assert "<ns1:Equipment" in record.metadata
