"""Concurrency regression tests for ORCID works_bulk."""

import httpx
import pytest

from bibliofabric import APIError, ConfigurationError
from bibliofabric._async import _concurrency
from bibliofabric.orcid import OrcidClient, OrcidSettings


async def test_works_bulk_concurrency_order_and_cancellation():
    lock = _concurrency.Lock()
    inflight = 0
    peak = 0
    started: list[str] = []
    fail_first = False

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal inflight, peak
        codes = request.url.path.rsplit("/", 1)[-1].split(",")
        first_code = codes[0]
        async with lock:
            started.append(first_code)
            inflight += 1
            peak = max(peak, inflight)
        try:
            if fail_first and first_code == "1":
                return httpx.Response(500, text="server error", request=request)
            await _concurrency.sleep(0.04 if first_code == "1" else 0.01)
            bulk = [{"work": {"put-code": int(code)}} for code in codes]
            return httpx.Response(200, json={"bulk": bulk}, request=request)
        finally:
            async with lock:
                inflight -= 1

    settings = OrcidSettings(
        _env_file=None,
        max_requests_per_second=None,
        max_concurrency=4,
        max_retries=0,
        access_token=None,
        client_id=None,
        client_secret=None,
    )
    codes = list(range(1, 401))  # 4 chunks of 100
    orcid = "0000-0002-1825-0097"
    async with (
        httpx.AsyncClient(
            base_url="https://pub.orcid.org/v3.0/",
            transport=httpx.MockTransport(handler),
        ) as http_client,
        OrcidClient(settings=settings, http_client=http_client) as client,
    ):
        works = await client.activities.works_bulk(orcid, codes)
        assert [w.put_code for w in works] == codes
        assert peak == 4

        peak = 0
        works = await client.activities.works_bulk(orcid, codes, concurrency=1)
        assert [w.put_code for w in works] == codes
        assert peak == 1

        before = len(started)
        for bad in (0, -1):
            with pytest.raises(ConfigurationError, match="concurrency"):
                await client.activities.works_bulk(orcid, codes, concurrency=bad)
        assert len(started) == before

        started.clear()
        fail_first = True
        with pytest.raises(APIError):
            await client.activities.works_bulk(orcid, codes, concurrency=1)
        assert "1" in started
        assert "201" not in started
        assert "301" not in started
