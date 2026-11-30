"""Request shape and response parsing for the documents resource (mocked).

Every response body is a fixture built from the documented answer shapes of
the BASE Interface Guide; the client is verified offline only.
"""

from datetime import UTC, datetime
from xml.etree import ElementTree

import pytest

from bibliofabric import APIError, AuthError, ConfigurationError, ValidationError
from bibliofabric.base import FACET_FIELDS, SORT_FIELDS, BaseClient, Document
from bibliofabric.base.solr import parse_doc

from ..conftest import SEARCH_URL, load_fixture


def search_xml(num_found: int, start: int, docids: list[str]) -> str:
    """Build a minimal documented search answer with one field per doc."""
    docs = "".join(
        f'<doc><str name="dcdocid">{docid}</str>'
        f'<str name="dctitle">Title {docid}</str></doc>'
        for docid in docids
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<response>"
        '<lst name="responseHeader"><int name="status">0</int></lst>'
        f'<result name="response" numFound="{num_found}" start="{start}">'
        f"{docs}</result>"
        "</response>"
    )


def xml_response(httpx_mock, name: str, status_code: int = 200):
    """Register a fixture XML answer for the next request."""
    httpx_mock.add_response(
        status_code=status_code,
        content=load_fixture(name),
        headers={"content-type": "application/xml; charset=utf-8"},
    )


async def test_search_sends_base_params(httpx_mock, client):
    xml_response(httpx_mock, "search_empty.xml")
    page = await client.documents.search(query="dctitle:algebra")
    request = httpx_mock.get_requests()[0]
    assert str(request.url) == (
        f"{SEARCH_URL}?func=PerformSearch&hits=10&offset=0&query=dctitle%3Aalgebra"
    )
    assert page.total == 0
    assert page.results == []


async def test_search_page_size_is_capped_at_125(httpx_mock, client):
    xml_response(httpx_mock, "search_empty.xml")
    await client.documents.search(query="algebra", page_size=500)
    assert httpx_mock.get_requests()[0].url.params["hits"] == "125"


async def test_search_offset_paging(httpx_mock, client):
    xml_response(httpx_mock, "search_empty.xml")
    page = await client.documents.search(query="algebra", page=3, page_size=10)
    request = httpx_mock.get_requests()[0]
    assert request.url.params["offset"] == "20"
    assert page.page == 3


async def test_search_rejects_offset_beyond_999(httpx_mock, client):
    with pytest.raises(ConfigurationError, match="max_offset"):
        await client.documents.search(query="algebra", page=9, page_size=125)
    assert httpx_mock.get_requests() == []


@pytest.mark.parametrize(
    ("sort", "expected"),
    [
        ("dcyear desc", "dcyear desc"),
        ("dcyear:desc", "dcyear desc"),
        (["dcyear", "desc"], "dcyear desc"),
    ],
)
async def test_search_sends_sortby_normalized(httpx_mock, client, sort, expected):
    xml_response(httpx_mock, "search_empty.xml")
    await client.documents.search(query="algebra", sort=sort)
    assert httpx_mock.get_requests()[0].url.params["sortby"] == expected


@pytest.mark.parametrize("sort", ["banana desc", "dcyear", "dcyear sideways", ""])
async def test_search_rejects_unknown_sort(client, sort):
    with pytest.raises(ConfigurationError, match="sort order"):
        await client.documents.search(query="algebra", sort=sort)


async def test_search_sends_fields(httpx_mock, client):
    xml_response(httpx_mock, "search_empty.xml")
    await client.documents.search(query="algebra", select=["dctitle", "dcyear"])
    assert httpx_mock.get_requests()[0].url.params["fields"] == "dctitle,dcyear"


async def test_search_prefixes_facet_filters(httpx_mock, client):
    xml_response(httpx_mock, "search_empty.xml")
    await client.documents.search(
        query="unix", filters={"dcsubject": "computer science", "dcyear": 2008}
    )
    params = httpx_mock.get_requests()[0].url.params
    assert params["f_dcsubject"] == "computer science"
    assert params["f_dcyear"] == "2008"


async def test_search_passes_extra_params(httpx_mock, client):
    xml_response(httpx_mock, "search_empty.xml")
    await client.documents.search(
        query="unix",
        params={"boost": "oa", "facets": "dcsubject,dcyear", "facet_limit": "10"},
    )
    params = httpx_mock.get_requests()[0].url.params
    assert params["boost"] == "oa"
    assert params["facets"] == "dcsubject,dcyear"
    assert params["facet_limit"] == "10"


async def test_count_sends_hits_zero(httpx_mock, client):
    xml_response(httpx_mock, "search_response.xml")
    total = await client.documents.count(query="creator:summann")
    request = httpx_mock.get_requests()[0]
    assert request.url.params["hits"] == "0"
    assert request.url.params["func"] == "PerformSearch"
    assert total == 70


async def test_search_parses_documents(httpx_mock, client):
    xml_response(httpx_mock, "search_response.xml")
    page = await client.documents.search(query="creator:summann")
    assert page.total == 70
    first, second = page.results
    assert isinstance(first, Document)
    assert first.id == (
        "a3e98a979171fc179135968f2e5bbf5d7e8696f2ff964b6f02050bb479bcdf8b"
    )
    assert first.collection == "ftubbiepub"
    assert first.title == (
        "10 years BASE: A contribution to the worldwide development of repositories"
    )
    assert first.creator == ["Pieper, Dirk", "Summann, Friedrich"]
    assert first.author_ids[1] == "Summann, Friedrich | orcid:0000-0002-6297-3348"
    assert first.year == 2014
    assert first.date == "2014"
    assert first.open_access == 1
    assert first.harvest_date == datetime(2019, 9, 23, 12, 46, 37, tzinfo=UTC)
    assert first.dewey_tens == ["02"]
    assert second.doi == ["https://doi.org/10.1000/example"]
    assert second.publisher == ["Bielefeld University"]
    assert second.description.startswith("An abstract")
    assert second.rights_norm == ["cc0"]
    assert second.coverage == "Bielefeld"
    assert second.open_access == 2


async def test_search_meta_carries_facets_and_request_echo(httpx_mock, client):
    xml_response(httpx_mock, "search_response.xml")
    page = await client.documents.search(query="creator:summann")
    facets = page.meta["facet_counts"]["facet_fields"]
    assert facets["f_dcsubject"]["ddc:020"] == 42
    assert facets["f_dcyear"]["2017"] == 5
    assert page.meta["maxScore"] == 8.910765
    assert page.meta["start"] == 0
    header = page.meta["responseHeader"]
    assert header["zkConnected"] is True
    assert header["status"] == 0
    assert header["params"]["q"] == "creator:summann"


async def test_iterate_walks_offsets_and_stops_on_total(httpx_mock, client):
    httpx_mock.add_response(content=search_xml(3, 0, ["a", "b"]))
    httpx_mock.add_response(content=search_xml(3, 2, ["c"]))
    records = [
        record
        async for record in client.documents.iterate(query="algebra", page_size=2)
    ]
    assert [record.id for record in records] == ["a", "b", "c"]
    offsets = [request.url.params["offset"] for request in httpx_mock.get_requests()]
    assert offsets == ["0", "2"]
    assert httpx_mock.get_requests()[1].url.params["hits"] == "2"


async def test_iterate_limit_stops_early(httpx_mock, client):
    httpx_mock.add_response(content=search_xml(70, 0, ["a", "b"]))
    records = [
        record
        async for record in client.documents.iterate(
            query="algebra", page_size=2, limit=2
        )
    ]
    assert [record.id for record in records] == ["a", "b"]
    assert len(httpx_mock.get_requests()) == 1


async def test_error_status_raises_api_error_with_body(httpx_mock, client):
    xml_response(httpx_mock, "error.xml", status_code=400)
    with pytest.raises(APIError, match="Collection 'xyz' not found"):
        await client.documents.search(query="algebra", filters={"coll": "xyz"})


async def test_error_root_with_200_raises_api_error(httpx_mock, client):
    xml_response(httpx_mock, "error.xml")
    with pytest.raises(APIError, match="error body"):
        await client.documents.search(query="algebra")


async def test_non_xml_body_raises_api_error(httpx_mock, client):
    httpx_mock.add_response(
        status_code=200,
        text="The system is currently unavailable due to system maintenance.",
    )
    with pytest.raises(APIError, match="not valid XML"):
        await client.documents.search(query="algebra")


async def test_access_denied_status_raises_auth_error(httpx_mock, client):
    httpx_mock.add_response(
        status_code=403,
        text="Access denied for IP address 10.0.0.1 and user agent xyz.",
    )
    with pytest.raises(AuthError, match="Access denied"):
        await client.documents.search(query="algebra")


async def test_batch_get_is_disabled(httpx_mock, client):
    with pytest.raises(ConfigurationError, match=r"get\(\) per id"):
        await client.documents.batch_get(["a", "b"])
    assert httpx_mock.get_requests() == []


async def test_bad_record_raises_validation_error(httpx_mock, client):
    httpx_mock.add_response(
        content=search_xml(1, 0, ["a"]).replace(
            '<str name="dctitle">Title a</str>', '<int name="dctitle">3</int>'
        )
    )
    with pytest.raises(ValidationError) as error:
        await client.documents.search(query="algebra")
    assert error.value.request is not None


def test_document_tolerates_undocumented_keys():
    root = ElementTree.fromstring(
        '<doc><str name="dcnewfield">value</str><str name="dcdocid">a</str></doc>'
    )
    record = parse_doc(root)
    document = Document.model_validate(record)
    assert document.id == "a"
    assert record["dcnewfield"] == "value"


def test_dialect_constants_match_the_documented_fields():
    sortable = {"dchdate", "dccreator", "dctitle", "dcoa", "dcyear"}
    assert sortable == SORT_FIELDS
    assert "dcsubject" in FACET_FIELDS
    assert "dctitle" not in FACET_FIELDS


async def test_apikey_is_sent_and_redacted(settings, httpx_mock):
    async with BaseClient(settings=settings, api_key="sekret") as keyed_client:
        httpx_mock.add_response(
            content=load_fixture("error.xml"),
            status_code=400,
            headers={"content-type": "application/xml; charset=utf-8"},
        )
        with pytest.raises(APIError) as error:
            await keyed_client.documents.search(query="algebra")
    request = httpx_mock.get_requests()[0]
    assert request.url.params["apikey"] == "sekret"
    assert "sekret" not in str(error.value)


async def test_no_apikey_is_sent_without_credentials(httpx_mock, client):
    httpx_mock.add_response(content=search_xml(0, 0, []))
    await client.documents.search(query="algebra")
    assert "apikey" not in httpx_mock.get_requests()[0].url.params
