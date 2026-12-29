"""The ID Converter: request shape, get, exists, chunked batch, errors."""

import httpx
import pytest

from bibliofabric import APIError, ConfigurationError, NotFoundError, normalize_doi
from bibliofabric.pmc import IDCONV_MAX_IDS

from ..conftest import EMAIL, IDCONV_ROUTE, article, envelope, load_fixture, miss

VERSIONS = load_fixture("idconv_versions.json")
NOT_FOUND = load_fixture("idconv_not_found.json")
BATCH_200 = load_fixture("idconv_batch_200.json")
BATCH_200_RECORDS = {record["requested-id"]: record for record in BATCH_200["records"]}
BATCH_201_ERROR = load_fixture("idconv_batch_201_error.json")
ACCID_ERROR = load_fixture("idconv_idtype_accid_error.json")
DOIS = [
    normalize_doi(record["requested-id"])
    for record in load_fixture("idconv_dois.json")["records"]
]
DOI_WARNINGS = load_fixture("idconv_doi_warnings.json")


def last_request(httpx_mock) -> httpx.Request:
    return httpx_mock.get_requests()[-1]


def last_params(httpx_mock) -> dict[str, str]:
    return dict(last_request(httpx_mock).url.params)


def mocking(httpx_mock, records: dict[str, dict] | None = None) -> None:
    """Answer every ID Converter request with a hit for each id it asks for.

    ``records`` holds the answers for particular ids (keyed by the id as it is
    sent); the 200 recorded PMCIDs of the batch fixture answer as recorded;
    every other id resolves to a bare record that echoes it.
    """
    by_id = {record_id: article(record_id) for record_id in BATCH_200_RECORDS}
    by_id.update(BATCH_200_RECORDS)
    by_id.update(records or {})

    def callback(request: httpx.Request) -> httpx.Response:
        requested = request.url.params["ids"].split(",")
        return httpx.Response(
            200, json=envelope([by_id.get(i, article(i)) for i in requested])
        )

    httpx_mock.add_callback(callback, url=IDCONV_ROUTE, is_reusable=True)


async def test_get_sends_one_normalized_id_with_its_type(client, httpx_mock):
    doi = "10.1136/archdischild-2015-309789"
    mocking(httpx_mock, {doi: article(doi, pmcid="PMC7611378", pmid=27102758)})
    ids = await client.articles.get(f"https://doi.org/{doi.upper()}")
    assert last_request(httpx_mock).url.path == "/tools/idconv/api/v1/articles/"
    assert last_params(httpx_mock) == {
        "format": "json",
        "tool": "bibliofabric",
        "email": EMAIL,
        "ids": doi,
        "idtype": "doi",
    }
    assert ids.pmcid == "PMC7611378"
    assert ids.pmid == "27102758"
    assert ids.requested_id == doi
    assert ids.errmsg is None
    assert ids.versions == [] and ids.current_version is None


@pytest.mark.parametrize(
    ("value", "id_type", "sent"),
    [
        ("PMC7611378", "pmcid", "PMC7611378"),
        ("https://pmc.ncbi.nlm.nih.gov/articles/PMC7611378/", "pmcid", "PMC7611378"),
        ("27102758", "pmid", "27102758"),
        ("https://pubmed.ncbi.nlm.nih.gov/27102758/", "pmid", "27102758"),
        ("NIHMS1875253", "mid", "NIHMS1875253"),
        ("10.1136/archdischild-2015-309789", "doi", "10.1136/archdischild-2015-309789"),
    ],
)
async def test_get_reads_the_type_from_the_shape(
    client, httpx_mock, value, id_type, sent
):
    """A bare number is a PMID, as upstream; PMCIDs keep their prefix."""
    mocking(httpx_mock)
    await client.articles.get(value)
    assert last_params(httpx_mock)["ids"] == sent
    assert last_params(httpx_mock)["idtype"] == id_type


async def test_get_with_versions_and_aiid(client, httpx_mock):
    httpx_mock.add_response(json=VERSIONS, url=IDCONV_ROUTE)
    ids = await client.articles.get("PMC10000338", versions=True, show_aiid=True)
    assert last_params(httpx_mock)["versions"] == "yes"
    assert last_params(httpx_mock)["showaiid"] == "yes"
    assert ids.aiid == 10444604
    assert [version.pmcid for version in ids.versions] == [
        "PMC10000338.1",
        "PMC10000338.2",
    ]
    current = ids.current_version
    assert current is not None
    assert current.pmcid == "PMC10000338.2"
    assert current.current is True


async def test_get_leaves_versions_out_by_default(client, httpx_mock):
    mocking(httpx_mock)
    await client.articles.get("PMC7611378")
    assert "versions" not in last_params(httpx_mock)
    assert "showaiid" not in last_params(httpx_mock)


async def test_get_of_an_unknown_id_raises_not_found(client, httpx_mock):
    """A miss is HTTP 200 with a record that carries ``errmsg``."""
    httpx_mock.add_response(json=NOT_FOUND, url=IDCONV_ROUTE)
    with pytest.raises(NotFoundError, match="Identifier not found in PMC"):
        await client.articles.get("PMC99999999")


async def test_exists_reports_whether_the_id_resolves(client, httpx_mock):
    mocking(httpx_mock)
    assert await client.articles.exists("PMC7611378") is True
    httpx_mock.add_response(json=NOT_FOUND, url=IDCONV_ROUTE)
    assert await client.articles.exists("PMC99999999") is False


@pytest.mark.parametrize("value", ["", "not-an-id", "PMC", "10.1234", "NIHMS 1"])
async def test_get_rejects_an_id_of_no_known_shape(client, value):
    with pytest.raises(
        ConfigurationError, match="not an id the PMC ID Converter reads"
    ):
        await client.articles.get(value)


async def test_get_rejects_field_selection_without_a_request(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="does not support field selection"):
        await client.articles.get("PMC7611378", select=["pmcid"])
    assert not httpx_mock.get_requests()


async def test_batch_get_chunks_at_200_ids(client, httpx_mock):
    """200 ids answer ``ok``; 201 answer 400, so the chunks stay at 200."""
    ids = list(BATCH_200_RECORDS)
    extra = [f"PMC{90000000 + number}" for number in range(250)]
    mocking(httpx_mock, {i: miss(i) for i in extra})
    found = await client.articles.batch_get([*ids, *extra])
    requests = httpx_mock.get_requests()
    # The chunks may be sent concurrently, so only their sizes are fixed.
    sizes = [len(request.url.params["ids"].split(",")) for request in requests]
    assert sorted(sizes) == [50, IDCONV_MAX_IDS, IDCONV_MAX_IDS]
    assert set(found) == set(ids)
    assert all(request.url.params["idtype"] == "pmcid" for request in requests)


async def test_batch_get_keeps_the_requested_ids_as_keys_and_drops_misses(
    client, httpx_mock
):
    mocking(
        httpx_mock,
        {
            "PMC1": article("PMC1", pmid=1, doi="10.1/a"),
            "PMC2": article("PMC2", pmid=2),
            "PMC3": miss("PMC3"),
        },
    )
    found = await client.articles.batch_get(["PMC1", "PMC2", "PMC3", "PMC3"])
    assert list(found) == ["PMC1", "PMC2"]
    assert found["PMC1"].pmid == "1"
    assert found["PMC1"].doi == "10.1/a"


async def test_batch_get_of_dois_normalizes_the_ids(client, httpx_mock):
    mocking(httpx_mock)
    found = await client.articles.batch_get(
        [f"https://doi.org/{doi.upper()}" for doi in DOIS]
    )
    request = httpx_mock.get_requests()[0]
    assert request.url.params["idtype"] == "doi"
    assert request.url.params["ids"].split(",") == DOIS
    assert list(found) == DOIS


async def test_batch_get_field_pmcid_reads_bare_numbers(client, httpx_mock):
    """Both spellings of one PMCID are sent with the prefix, as one id."""
    mocking(httpx_mock, {"PMC7611378": article("PMC7611378", pmid=27102758)})
    found = await client.articles.batch_get(["7611378", "PMC7611378"], field="pmcid")
    assert last_params(httpx_mock)["idtype"] == "pmcid"
    assert last_params(httpx_mock)["ids"] == "PMC7611378"
    assert list(found) == ["PMC7611378"]
    assert found["PMC7611378"].pmid == "27102758"


async def test_batch_get_passes_versions_to_every_chunk(client, httpx_mock):
    mocking(httpx_mock)
    await client.articles.batch_get(["PMC1", "PMC2"], batch_size=1, versions=True)
    assert len(httpx_mock.get_requests()) == 2
    assert all(
        request.url.params["versions"] == "yes" for request in httpx_mock.get_requests()
    )


async def test_batch_get_with_no_id_sends_nothing(client, httpx_mock):
    assert await client.articles.batch_get([]) == {}
    assert not httpx_mock.get_requests()


async def test_batch_get_of_a_single_string_raises_without_a_request(
    client, httpx_mock
):
    with pytest.raises(ConfigurationError, match="not a single string"):
        await client.articles.batch_get("PMC7611378")
    assert not httpx_mock.get_requests()


async def test_batch_get_of_mixed_id_types_raises_without_a_request(client, httpx_mock):
    """The converter takes one id type per request and answers 400 otherwise."""
    with pytest.raises(ConfigurationError, match="one id type per request"):
        await client.articles.batch_get(["PMC7611378", "27102758"])
    assert not httpx_mock.get_requests()


@pytest.mark.parametrize("field", ["accid", "id", "auto"])
async def test_batch_get_rejects_an_unknown_field(client, field):
    with pytest.raises(ConfigurationError, match="field must be one of"):
        await client.articles.batch_get(["PMC7611378"], field=field)


async def test_batch_get_rejects_an_id_that_is_not_of_the_field(client):
    with pytest.raises(ConfigurationError, match="is not a PMID"):
        await client.articles.batch_get(["PMC7611378"], field="pmid")


async def test_upstream_400_raises_api_error_with_its_message(client, httpx_mock):
    """The recorded answer to 201 ids: HTTP 400, no record."""
    httpx_mock.add_response(json=BATCH_201_ERROR, status_code=400, url=IDCONV_ROUTE)
    with pytest.raises(APIError, match="maximum number of identifiers"):
        await client.articles.batch_get(["PMC1"])


async def test_error_envelope_with_status_200_raises_api_error(client, httpx_mock):
    httpx_mock.add_response(json=ACCID_ERROR, url=IDCONV_ROUTE)
    with pytest.raises(APIError, match="is not a valid choice"):
        await client.articles.batch_get(["PMC1"])


@pytest.mark.parametrize(
    "body",
    [{"status": "ok"}, {"status": "ok", "records": "none"}, ["not", "an", "envelope"]],
)
async def test_body_without_a_records_list_raises_api_error(client, httpx_mock, body):
    """A malformed answer is an error, not an empty batch."""
    httpx_mock.add_response(json=body, url=IDCONV_ROUTE)
    with pytest.raises(APIError):
        await client.articles.batch_get(["PMC1"])


async def test_answer_without_records_is_not_found(client, httpx_mock):
    httpx_mock.add_response(json=envelope([]), url=IDCONV_ROUTE)
    with pytest.raises(NotFoundError, match="no record"):
        await client.articles.get("PMC1")


async def test_last_warnings_report_the_upstream_warnings(client, httpx_mock):
    """Without ``tool`` and ``email`` the converter warns instead of refusing."""
    httpx_mock.add_response(json=DOI_WARNINGS, url=IDCONV_ROUTE)
    ids = await client.articles.get("PMC7611378")
    assert ids.pmcid == "PMC7611378"
    assert client.articles.last_warnings == (
        "query param `email` is missing.",
        "query param `tool` is missing.",
    )


async def test_real_batch_of_200_records_validates(client, httpx_mock):
    httpx_mock.add_response(json=BATCH_200, url=IDCONV_ROUTE)
    found = await client.articles.batch_get(list(BATCH_200_RECORDS))
    assert len(found) == 200
    without_pmid = [ids.requested_id for ids in found.values() if ids.pmid is None]
    assert len(without_pmid) == 15
    assert all(isinstance(ids.pmid, str) for ids in found.values() if ids.pmid)


@pytest.mark.parametrize(
    "operation", ["search", "iterate", "collect", "first", "count"]
)
async def test_record_operations_the_converter_lacks_raise(
    client, httpx_mock, operation
):
    with pytest.raises(ConfigurationError, match="does not support"):
        await getattr(client.articles, operation)()
    assert not httpx_mock.get_requests()
