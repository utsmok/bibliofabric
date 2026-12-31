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


async def test_batch_get_is_disabled(client):
    with pytest.raises(ConfigurationError, match="batch_get is disabled"):
        await client.awards.batch_get(["1052893"])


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
