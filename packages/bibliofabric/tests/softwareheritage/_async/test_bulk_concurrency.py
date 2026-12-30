"""Concurrency regression tests for SoftwareHeritage KnownResource.check."""

import json

import httpx
import pytest

from bibliofabric import APIError, ConfigurationError
from bibliofabric._async import _concurrency
from bibliofabric.softwareheritage import (
    SoftwareHeritageClient,
    SoftwareHeritageSettings,
)


async def test_known_check_concurrency_order_and_cancellation():
    lock = _concurrency.Lock()
    inflight = 0
    peak = 0
    started: list[str] = []
    fail_first = False

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal inflight, peak
        chunk_swhids = json.loads(request.content.decode("utf-8"))
        first_swhid = chunk_swhids[0]
        async with lock:
            started.append(first_swhid)
            inflight += 1
            peak = max(peak, inflight)
        try:
            if fail_first and first_swhid == swhids[0]:
                return httpx.Response(500, text="server error", request=request)
            await _concurrency.sleep(0.04 if first_swhid == swhids[0] else 0.01)
            payload = {swhid: {"known": True} for swhid in chunk_swhids}
            return httpx.Response(200, json=payload, request=request)
        finally:
            async with lock:
                inflight -= 1

    settings = SoftwareHeritageSettings(
        _env_file=None,
        max_requests_per_second=None,
        max_concurrency=2,
        max_retries=0,
    )
    # 2500 SWHIDs -> 3 chunks (1000, 1000, 500)
    swhids = [f"swh:1:cnt:{i:040x}" for i in range(2500)]
    async with (
        httpx.AsyncClient(
            base_url="https://archive.softwareheritage.org/api/1/",
            transport=httpx.MockTransport(handler),
        ) as http_client,
        SoftwareHeritageClient(settings=settings, http_client=http_client) as client,
    ):
        checks = await client.known.check(swhids)
        assert list(checks.keys()) == swhids
        assert peak == 2

        peak = 0
        checks = await client.known.check(swhids, concurrency=1)
        assert list(checks.keys()) == swhids
        assert peak == 1

        before = len(started)
        for bad in (0, -1):
            with pytest.raises(ConfigurationError, match="concurrency"):
                await client.known.check(swhids, concurrency=bad)
        assert len(started) == before

        started.clear()
        fail_first = True
        with pytest.raises(APIError):
            await client.known.check(swhids, concurrency=1)
        assert swhids[0] in started
        assert swhids[2000] not in started
