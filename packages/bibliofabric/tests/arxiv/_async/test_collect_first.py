"""The bounded collect() and first() helpers over search and iterate()."""

import httpx
import pytest

from bibliofabric.arxiv import ConfigurationError

from ..conftest import entry, feed


def params(request: httpx.Request) -> dict[str, str]:
    return dict(request.url.params)


async def test_collect_returns_every_record(client, httpx_mock):
    httpx_mock.add_response(text=feed(entry("1v1") + entry("2v1"), total=2))
    records = await client.query.collect("all:electron")
    assert [record.versioned_id for record in records] == ["1v1", "2v1"]
    assert len(httpx_mock.get_requests()) == 1


async def test_collect_stops_at_the_limit(client, httpx_mock):
    httpx_mock.add_response(text=feed(entry("1v1") + entry("2v1"), total=50))
    records = await client.query.collect("all:electron", limit=2)
    assert [record.versioned_id for record in records] == ["1v1", "2v1"]
    assert len(httpx_mock.get_requests()) == 1


async def test_collect_with_limit_zero_sends_no_request(client, httpx_mock):
    assert await client.query.collect("all:electron", limit=0) == []
    assert httpx_mock.get_requests() == []


async def test_collect_rejects_a_negative_limit(client):
    with pytest.raises(ConfigurationError, match="limit"):
        await client.query.collect("all:electron", limit=-1)


async def test_first_asks_for_one_result_and_passes_the_sort(client, httpx_mock):
    httpx_mock.add_response(text=feed(entry("1706.03762v7"), total=5))
    record = await client.query.first(
        "cat:cs.CL", sort_by="submittedDate", sort_order="descending"
    )
    assert record is not None
    assert record.arxiv_id == "1706.03762"
    query = params(httpx_mock.get_requests()[-1])
    assert query["max_results"] == "1"
    assert query["sortBy"] == "submittedDate"
    assert query["sortOrder"] == "descending"


async def test_first_returns_none_on_an_empty_feed(client, httpx_mock):
    httpx_mock.add_response(text=feed(total=0))
    assert await client.query.first("all:nothing") is None
