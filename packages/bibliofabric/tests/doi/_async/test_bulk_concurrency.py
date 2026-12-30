"""Concurrency regression tests for DoiClient.agencies."""

import httpx
import pytest

from bibliofabric import APIError, ConfigurationError
from bibliofabric._async import _concurrency
from bibliofabric.doi import DoiClient, DoiSettings


async def test_agencies_concurrency_order_and_cancellation():
    lock = _concurrency.Lock()
    inflight = 0
    peak = 0
    started: list[str] = []
    fail_first = False

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal inflight, peak
        chunk = request.url.path.rsplit("/ra/", 1)[-1]
        chunk_dois = chunk.split(",")
        first_doi = chunk_dois[0]
        async with lock:
            started.append(first_doi)
            inflight += 1
            peak = max(peak, inflight)
        try:
            if fail_first and first_doi == dois[0]:
                return httpx.Response(500, text="server error", request=request)
            await _concurrency.sleep(0.04 if first_doi == dois[0] else 0.01)
            rows = [{"DOI": doi, "RA": "Crossref"} for doi in chunk_dois]
            return httpx.Response(200, json=rows, request=request)
        finally:
            async with lock:
                inflight -= 1

    settings = DoiSettings(
        _env_file=None,
        max_requests_per_second=None,
        max_concurrency=2,
        max_retries=0,
    )
    dois = [f"10.1234/doi-{i:04d}" for i in range(300)]  # 3 chunks of 100
    async with (
        httpx.AsyncClient(
            base_url="https://doi.org/",
            transport=httpx.MockTransport(handler),
        ) as http_client,
        DoiClient(settings=settings, http_client=http_client) as client,
    ):
        answers = await client.agencies(dois)
        assert [answer.doi for answer in answers] == dois
        assert peak == 2

        peak = 0
        answers = await client.agencies(dois, concurrency=1)
        assert [answer.doi for answer in answers] == dois
        assert peak == 1

        before = len(started)
        for bad in (0, -1):
            with pytest.raises(ConfigurationError, match="concurrency"):
                await client.agencies(dois, concurrency=bad)
        assert len(started) == before

        started.clear()
        fail_first = True
        with pytest.raises(APIError):
            await client.agencies(dois, concurrency=1)
        assert dois[0] in started
        assert dois[200] not in started
