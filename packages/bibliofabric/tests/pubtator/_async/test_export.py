"""Request shape and response parsing of the export resource (mocked)."""

import pytest

from bibliofabric import APIError, ConfigurationError, NotFoundError, RateLimitError

from ..conftest import load_fixture


async def test_get_builds_the_pmids_parameter(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("biocjson_document.json"))

    document = await client.export.get("34728118")

    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/research/pubtator3-api/publications/export/biocjson"
    assert request.url.params["pmids"] == "34728118"
    assert "full" not in request.url.params
    assert document.id == "22685658"
    assert document.pmid == 22685658
    passage = document.passages[0]
    assert passage.infons["type"] == "title"
    annotation = passage.annotations[0]
    assert annotation.infons.name == "Neoplasms"
    assert annotation.infons.normalized_id == "D009369"
    assert annotation.locations[0].offset == 0


async def test_get_sends_full_flag(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("biocjson_fulltext.json"))

    document = await client.export.get("22685658", full=True)

    request = httpx_mock.get_requests()[0]
    assert request.url.params["pmids"] == "22685658"
    assert request.url.params["full"] == "true"
    assert document.pmcid == "PMC3364583"
    assert document.id == "3364583"
    assert document.relations_display[0].name.startswith("treat|")


async def test_get_unknown_pmid_raises_not_found(httpx_mock, client):
    httpx_mock.add_response(
        status_code=400, json={"detail": "Could not retrieve publications"}
    )

    with pytest.raises(NotFoundError):
        await client.export.get("99999999999")


async def test_get_400_without_json_body_raises_not_found(httpx_mock, client):
    httpx_mock.add_response(status_code=400, text="Bad Request")

    with pytest.raises(NotFoundError):
        await client.export.get("99999999999")


async def test_get_503_propagates_api_error(httpx_mock, client):
    httpx_mock.add_response(status_code=503, text="no healthy upstream")

    with pytest.raises(APIError) as exc_info:
        await client.export.get("36092303")

    assert not isinstance(exc_info.value, NotFoundError)
    assert exc_info.value.status_code == 503


async def test_get_429_propagates_rate_limit_error(httpx_mock, client):
    httpx_mock.add_response(status_code=429, text="Too Many Requests")

    with pytest.raises(RateLimitError) as exc_info:
        await client.export.get("36092303")

    assert exc_info.value.status_code == 429


async def test_get_detached_api_error_propagates(monkeypatch, client):
    async def raise_detached(ids, *, full=False):
        raise APIError("upstream failed without response")

    monkeypatch.setattr(client.export, "by_ids", raise_detached)

    with pytest.raises(APIError) as exc_info:
        await client.export.get("36092303")

    assert not isinstance(exc_info.value, NotFoundError)
    assert exc_info.value.status_code is None


async def test_get_accepts_int_ids(httpx_mock, client):
    httpx_mock.add_response(json=load_fixture("biocjson_document.json"))

    document = await client.export.get(22685658)

    assert httpx_mock.get_requests()[0].url.params["pmids"] == "22685658"
    assert document.pmid == 22685658


async def test_by_ids_chunks_at_100(httpx_mock, client):
    document = load_fixture("biocjson_document.json")
    ids = [str(22685658 + n) for n in range(150)]
    for _ in range(2):
        httpx_mock.add_response(json=document)

    documents = await client.export.by_ids(ids)

    requests = httpx_mock.get_requests()
    assert len(requests) == 2
    chunks = sorted(tuple(r.url.params["pmids"].split(",")) for r in requests)
    assert chunks == [tuple(ids[:100]), tuple(ids[100:])]
    assert len(documents) == 2


async def test_by_ids_rejects_bare_string(client):
    with pytest.raises(ConfigurationError, match="sequence of PMIDs"):
        await client.export.by_ids("22685658")


async def test_by_ids_surfaces_upstream_rejection(httpx_mock, client):
    httpx_mock.add_response(
        status_code=400, json={"detail": "Could not retrieve publications"}
    )

    with pytest.raises(APIError):
        await client.export.by_ids(["22685658", "99999999999"])


async def test_raw_returns_the_plaintext_body(httpx_mock, client):
    httpx_mock.add_response(text="22685658|t|Title text\n22685658|a|Abstract.\n")

    text = await client.export.raw([22685658])

    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/research/pubtator3-api/publications/export/pubtator"
    assert request.url.params["pmids"] == "22685658"
    assert text.startswith("22685658|t|")


async def test_raw_biocxml(httpx_mock, client):
    httpx_mock.add_response(text="<?xml version='1.0'?><collection></collection>")

    text = await client.export.raw([22685658], "biocxml")

    request = httpx_mock.get_requests()[0]
    assert request.url.path == "/research/pubtator3-api/publications/export/biocxml"
    assert text.startswith("<?xml")


async def test_raw_rejects_unknown_format(client):
    with pytest.raises(ConfigurationError, match="pubtator.*biocxml"):
        await client.export.raw([22685658], "biocjson2")


async def test_raw_empty_ids_answers_empty_string(client):
    assert await client.export.raw([]) == ""
