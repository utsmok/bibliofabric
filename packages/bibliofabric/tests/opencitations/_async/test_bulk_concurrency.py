"""Concurrency regression tests for OpenCitations MetaResource.metadata."""

import httpx
import pytest

from bibliofabric import APIError, ConfigurationError
from bibliofabric._async import _concurrency
from bibliofabric.opencitations import OpenCitationsClient, OpenCitationsSettings


async def test_meta_metadata_concurrency_order_and_cancellation():
    lock = _concurrency.Lock()
    inflight = 0
    peak = 0
    started: list[str] = []
    fail_first = False

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal inflight, peak
        chunk = request.url.path.rsplit("/metadata/", 1)[-1]
        chunk_ids = chunk.split("__")
        first_id = chunk_ids[0]
        async with lock:
            started.append(first_id)
            inflight += 1
            peak = max(peak, inflight)
        try:
            if fail_first and first_id == ids[0]:
                return httpx.Response(500, text="server error", request=request)
            await _concurrency.sleep(0.04 if first_id == ids[0] else 0.01)
            rows = [{"id": item, "title": f"Title {item}"} for item in chunk_ids]
            return httpx.Response(200, json=rows, request=request)
        finally:
            async with lock:
                inflight -= 1

    settings = OpenCitationsSettings(
        _env_file=None,
        max_requests_per_second=None,
        max_concurrency=3,
        max_retries=0,
        access_token=None,
    )
    # 300 ~40-char IDs exceed 4000 chars per chunk -> 3+ chunks
    ids = [f"doi:10.1234/item-{i:020d}" for i in range(300)]
    async with (
        httpx.AsyncClient(
            base_url="https://api.opencitations.net/",
            transport=httpx.MockTransport(handler),
        ) as http_client,
        OpenCitationsClient(settings=settings, http_client=http_client) as client,
    ):
        rows = await client.meta.metadata(ids)
        assert [row.id for row in rows] == ids
        assert peak == 3

        peak = 0
        rows = await client.meta.metadata(ids, concurrency=1)
        assert [row.id for row in rows] == ids
        assert peak == 1

        before = len(started)
        for bad in (0, -1):
            with pytest.raises(ConfigurationError, match="concurrency"):
                await client.meta.metadata(ids, concurrency=bad)
        assert len(started) == before

        started.clear()
        fail_first = True
        with pytest.raises(APIError):
            await client.meta.metadata(ids, concurrency=1)
        assert ids[0] in started
        assert len(started) < 3
