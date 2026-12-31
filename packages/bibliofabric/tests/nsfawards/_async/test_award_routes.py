"""The by-id, project outcomes, and exists routes."""

import httpx
import pytest

from bibliofabric import ConfigurationError, NotFoundError
from bibliofabric.nsfawards import NsfAwardsClient

from ..conftest import load_fixture

BY_ID = load_fixture("award_by_id.json")
MISS = load_fixture("awards_empty.json")


async def test_get_returns_the_award(client, httpx_mock):
    httpx_mock.add_response(json=BY_ID)
    award = await client.awards.get("1052893")
    assert award.id == "1052893"
    request = httpx_mock.get_requests()[-1]
    assert request.url.path == "/services/v1/awards/1052893.json"


async def test_get_unknown_id_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(json=MISS)
    with pytest.raises(NotFoundError):
        await client.awards.get("99999999999")


async def test_exists_probes_the_get_route(client, httpx_mock):
    httpx_mock.add_response(json=BY_ID)
    httpx_mock.add_response(json=MISS)
    assert await client.awards.exists("1052893") is True
    assert await client.awards.exists("99999999999") is False
    methods = [request.method for request in httpx_mock.get_requests()]
    assert methods == ["GET", "GET"]


async def test_project_outcomes_returns_the_award(client, httpx_mock):
    httpx_mock.add_response(json=BY_ID)
    award = await client.awards.project_outcomes("1052893")
    assert award.id == "1052893"
    request = httpx_mock.get_requests()[-1]
    assert request.url.path == "/services/v1/awards/1052893/projectoutcomes.json"


async def test_project_outcomes_unknown_id_raises_not_found(client, httpx_mock):
    httpx_mock.add_response(json=MISS)
    with pytest.raises(NotFoundError):
        await client.awards.project_outcomes("99999999999")


def _awards_envelope(ids: list[str]) -> dict:
    return {
        "response": {
            "metadata": {"totalCount": len(ids), "rpp": len(ids), "offset": 0},
            "award": [
                {"id": award_id, "title": f"Award {award_id}"} for award_id in ids
            ],
        }
    }


async def test_batch_get_sends_comma_joined_ids(client, httpx_mock):
    httpx_mock.add_response(json=_awards_envelope(["2535438", "2535115"]))
    result = await client.awards.batch_get(["2535438", "2535115"])
    assert sorted(result) == ["2535115", "2535438"]
    assert result["2535438"].title == "Award 2535438"
    request = httpx_mock.get_requests()[-1]
    assert request.url.path == "/services/v1/awards.json"
    params = dict(request.url.params)
    assert params["id"] == "2535438,2535115"
    assert params["rpp"] == "2"


async def test_batch_get_chunks_above_25_ids(client, httpx_mock):
    ids = [str(1000000 + i) for i in range(30)]
    # Chunks may run concurrently; return all awards in each mocked response.
    for _ in range(2):
        httpx_mock.add_response(json=_awards_envelope(ids))
    result = await client.awards.batch_get(ids)
    assert sorted(result) == ids
    requests = httpx_mock.get_requests()
    assert len(requests) == 2
    chunks = sorted(
        (dict(req.url.params)["id"].split(","), dict(req.url.params)["rpp"])
        for req in requests
    )
    assert chunks == [(ids[:25], "25"), (ids[25:], "5")]


async def test_batch_get_omits_missing_ids(client, httpx_mock):
    httpx_mock.add_response(json=_awards_envelope(["2535438"]))
    result = await client.awards.batch_get(["2535438", "9999999"])
    assert list(result) == ["2535438"]
    assert result["2535438"].id == "2535438"


async def test_batch_get_rejects_unsupported_field(client):
    with pytest.raises(ConfigurationError, match="batches by 'id' only"):
        await client.awards.batch_get(["2535438"], field="title")


async def test_awards_percent_encode_traversal_and_query_injection(settings):
    captured: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(200, json=MISS)

    payload = "../v2/refine?test=1#"
    async with (
        httpx.AsyncClient(transport=httpx.MockTransport(handler)) as hc,
        NsfAwardsClient(settings=settings, http_client=hc) as nsf,
    ):
        with pytest.raises(NotFoundError):
            await nsf.awards.get(payload)
        with pytest.raises(NotFoundError):
            await nsf.awards.project_outcomes(payload)

    assert [req.url.raw_path for req in captured] == [
        b"/services/v1/awards/..%2Fv2%2Frefine%3Ftest%3D1%23.json",
        b"/services/v1/awards/..%2Fv2%2Frefine%3Ftest%3D1%23/projectoutcomes.json",
    ]
    assert all(req.url.query == b"" for req in captured)


async def test_awards_reject_empty_and_dot_segment_ids(client):
    for bad_id in ("", "   ", ".", ".."):
        with pytest.raises(ConfigurationError):
            await client.awards.get(bad_id)
        with pytest.raises(ConfigurationError):
            await client.awards.project_outcomes(bad_id)
