"""The by-id, project outcomes, and exists routes."""

import pytest

from bibliofabric import ConfigurationError, NotFoundError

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
