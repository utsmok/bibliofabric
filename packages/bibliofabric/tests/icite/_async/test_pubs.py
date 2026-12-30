"""Outgoing request shape: paths, params, batching, guards."""

import pytest

from bibliofabric import APIError, ConfigurationError, NotFoundError
from bibliofabric.icite import ICiteClient

from ..conftest import BASE_URL, load_fixture

PUBLICATION = load_fixture("publication.json")
BATCH = load_fixture("pubs_batch.json")
EMPTY = load_fixture("empty.json")


def last_request(httpx_mock):
    return httpx_mock.get_requests()[-1]


async def test_get_uses_the_single_record_route(client, httpx_mock):
    httpx_mock.add_response(json={"data": [PUBLICATION]})
    record = await client.pubs.get("22897185")
    assert record.pmid == PUBLICATION["pmid"]
    assert record.relative_citation_ratio == PUBLICATION["relative_citation_ratio"]
    request = last_request(httpx_mock)
    assert request.url.path == "/api/pubs/22897185"
    assert request.headers["accept"] == "application/json"


async def test_get_accepts_the_pubmed_url_form(client, httpx_mock):
    httpx_mock.add_response(json={"data": [PUBLICATION]})
    await client.pubs.get("https://pubmed.ncbi.nlm.nih.gov/22897185/")
    assert last_request(httpx_mock).url.path == "/api/pubs/22897185"


async def test_get_rejects_non_pmid_ids_without_a_request(client, httpx_mock):
    for value in ("abc", "doi:10.1234/x", "PMC1234567"):
        with pytest.raises(ConfigurationError, match="bare PubMed ids"):
            await client.pubs.get(value)
    assert not httpx_mock.get_requests()


async def test_get_unknown_pmid_raises_not_found(client, httpx_mock):
    """The route answers 200 with ``{"data": []}`` for an id iCite lacks."""
    httpx_mock.add_response(json=EMPTY)
    with pytest.raises(NotFoundError):
        await client.pubs.get("99999999")


async def test_get_rejects_a_body_without_a_data_list(client, httpx_mock):
    httpx_mock.add_response(json={"products": [PUBLICATION]})
    with pytest.raises(APIError, match="no data list"):
        await client.pubs.get("22897185")


async def test_model_absorbs_unknown_fields(client, httpx_mock):
    httpx_mock.add_response(json={"data": [PUBLICATION]})
    record = await client.pubs.get("22897185")
    assert record.model_extra["_extra_unknown_key"] == "kept"


async def test_batch_get_by_pmid_joins_ids_into_one_parameter(client, httpx_mock):
    records = BATCH["data"]
    httpx_mock.add_response(json={"data": records[:2]})
    result = await client.pubs.batch_get_by_pmid(["22897185", str(records[1]["pmid"])])
    assert set(result) == {"22897185", str(records[1]["pmid"])}
    params = dict(last_request(httpx_mock).url.params)
    assert params == {"pmids": f"22897185,{records[1]['pmid']}"}


async def test_batch_get_normalizes_and_deduplicates(client, httpx_mock):
    httpx_mock.add_response(json={"data": [PUBLICATION]})
    result = await client.pubs.batch_get_by_pmid(
        ["22897185", "https://pubmed.ncbi.nlm.nih.gov/22897185/"]
    )
    assert list(result) == ["22897185"]
    assert dict(last_request(httpx_mock).url.params) == {"pmids": "22897185"}


async def test_batch_get_chunks_and_drops_missing_ids(client, httpx_mock):
    records = BATCH["data"]
    # Chunks run concurrently, so every answer carries every record.
    for _ in range(2):
        httpx_mock.add_response(json={"data": records})
    result = await client.pubs.batch_get_by_pmid(
        [
            "22897185",
            str(records[1]["pmid"]),
            "99999999",
            str(records[2]["pmid"]),
        ],
        batch_size=2,
    )
    assert sorted(
        dict(r.url.params)["pmids"] for r in httpx_mock.get_requests()
    ) == sorted([f"22897185,{records[1]['pmid']}", f"99999999,{records[2]['pmid']}"])
    assert set(result) == {"22897185", str(records[1]["pmid"]), str(records[2]["pmid"])}


async def test_batch_get_rejects_other_fields(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="batches by 'pmid' only"):
        await client.pubs.batch_get(["22897185"], field="doi")
    assert not httpx_mock.get_requests()


async def test_batch_get_rejects_a_single_string(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="sequence of PubMed ids"):
        await client.pubs.batch_get_by_pmid("22897185")
    assert not httpx_mock.get_requests()


async def test_exists_reads_the_record_list_not_the_status(client, httpx_mock):
    httpx_mock.add_response(json={"data": [PUBLICATION]})
    assert await client.pubs.exists("22897185") is True
    httpx_mock.add_response(json=EMPTY)
    assert await client.pubs.exists("99999999") is False
    assert [r.method for r in httpx_mock.get_requests()] == ["GET", "GET"]


@pytest.mark.parametrize("name", ["search", "iterate", "collect", "first", "count"])
async def test_list_operations_raise_without_a_request(client, httpx_mock, name):
    """The stub methods raise at call time; the API has no list route."""
    with pytest.raises(ConfigurationError, match="does not support"):
        getattr(client.pubs, name)()
    assert not httpx_mock.get_requests()


async def test_base_url_is_the_icite_api(settings):
    async with ICiteClient(settings=settings) as client:
        assert str(client.base_url) == BASE_URL
