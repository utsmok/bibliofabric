"""The bounded collect() helper over the paging routes."""

import pytest

from bibliofabric.rxiv import ConfigurationError

from ..conftest import envelope, load_fixture

BASE = "https://api.biorxiv.org"
RECORD = load_fixture("details_doi.json")["collection"][0]


async def test_details_collect_stops_at_the_limit(client, httpx_mock):
    httpx_mock.add_response(json=envelope([RECORD] * 30, cursor=0, count=30, total=90))
    records = await client.details.collect(
        "biorxiv", "2026-11-01", "2026-11-02", limit=5
    )
    assert len(records) == 5
    assert len(httpx_mock.get_requests()) == 1


async def test_details_collect_with_limit_zero_sends_no_request(client, httpx_mock):
    records = await client.details.collect(
        "biorxiv", "2026-11-01", "2026-11-02", limit=0
    )
    assert records == []
    assert httpx_mock.get_requests() == []


async def test_details_collect_rejects_a_negative_limit(client, httpx_mock):
    with pytest.raises(ConfigurationError, match="limit"):
        await client.details.collect("biorxiv", "2026-11-01", "2026-11-02", limit=-1)
    assert httpx_mock.get_requests() == []


async def test_published_collect_follows_the_cursor(client, httpx_mock):
    pub = load_fixture("pub.json")["collection"][0]
    httpx_mock.add_response(json=envelope([pub] * 3, cursor=0, count=3, total=6))
    httpx_mock.add_response(json=envelope([pub] * 3, cursor=3, count=3, total=6))
    records = await client.published.collect("biorxiv", "2026-11-01", "2026-11-02")
    assert len(records) == 6
    assert [str(request.url) for request in httpx_mock.get_requests()][0].endswith(
        "/pubs/biorxiv/2026-11-01/2026-11-02/0"
    )


async def test_funders_collect_stops_at_the_limit(client, httpx_mock):
    record = load_fixture("funder.json")["collection"][0]
    httpx_mock.add_response(
        url=f"{BASE}/funder/biorxiv/2025-06-01/2025-06-30/00k4n6c32/0",
        json=envelope([record] * 3, cursor=0, count=3, total=101),
    )
    records = await client.funders.collect(
        "biorxiv", "00k4n6c32", "2025-06-01", "2025-06-30", limit=2
    )
    assert len(records) == 2
    assert len(httpx_mock.get_requests()) == 1
