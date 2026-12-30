"""Concurrency regression tests for Pubtator ExportResource.by_ids."""

import httpx
import pytest

from bibliofabric import APIError, ConfigurationError
from bibliofabric._async import _concurrency
from bibliofabric.pubtator import PubtatorClient, PubtatorSettings


async def test_export_by_ids_concurrency_order_and_cancellation():
    lock = _concurrency.Lock()
    inflight = 0
    peak = 0
    started: list[str] = []
    fail_first = False

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal inflight, peak
        pmids = request.url.params["pmids"].split(",")
        first_id = pmids[0]
        async with lock:
            started.append(first_id)
            inflight += 1
            peak = max(peak, inflight)
        try:
            if fail_first and first_id == "1":
                return httpx.Response(500, text="server error", request=request)
            await _concurrency.sleep(0.04 if first_id == "1" else 0.01)
            docs = [{"id": pmid, "pmid": int(pmid), "passages": []} for pmid in pmids]
            return httpx.Response(200, json={"PubTator3": docs}, request=request)
        finally:
            async with lock:
                inflight -= 1

    settings = PubtatorSettings(
        _env_file=None,
        max_requests_per_second=None,
        max_concurrency=2,
        max_retries=0,
    )
    ids = [str(i) for i in range(1, 301)]  # 3 chunks of 100
    async with (
        httpx.AsyncClient(
            base_url="https://www.ncbi.nlm.nih.gov/research/pubtator3-api/",
            transport=httpx.MockTransport(handler),
        ) as http_client,
        PubtatorClient(settings=settings, http_client=http_client) as client,
    ):
        docs = await client.export.by_ids(ids)
        assert [doc.id for doc in docs] == ids
        assert peak == 2

        peak = 0
        docs = await client.export.by_ids(ids, concurrency=1)
        assert [doc.id for doc in docs] == ids
        assert peak == 1

        before = len(started)
        for bad in (0, -1):
            with pytest.raises(ConfigurationError, match="concurrency"):
                await client.export.by_ids(ids, concurrency=bad)
        assert len(started) == before

        started.clear()
        fail_first = True
        with pytest.raises(APIError):
            await client.export.by_ids(ids, concurrency=1)
        assert "1" in started
        assert "201" not in started
