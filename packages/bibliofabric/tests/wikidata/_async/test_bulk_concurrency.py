"""Concurrency regression tests for Wikidata UtilitiesResource bulk methods."""

import httpx
import pytest

from bibliofabric import APIError, ConfigurationError
from bibliofabric._async import _concurrency
from bibliofabric.wikidata import WikidataClient, WikidataSettings

CHECKED = {
    "id": "Q1$00000000-0000-0000-0000-000000000000",
    "mainsnak": {
        "hash": "a" * 40,
        "results": [
            {
                "status": "violation",
                "property": "P31",
                "constraint": {"id": "Q21503250", "type": "Q21503250"},
            }
        ],
    },
}


async def test_format_entities_concurrency_order_and_cancellation():
    lock = _concurrency.Lock()
    inflight = 0
    peak = 0
    started: list[str] = []
    fail_first = False

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal inflight, peak
        chunk_ids = request.url.params["ids"].split("|")
        first_id = chunk_ids[0]
        async with lock:
            started.append(first_id)
            inflight += 1
            peak = max(peak, inflight)
        try:
            if fail_first and first_id == "Q1":
                return httpx.Response(500, text="server error", request=request)
            await _concurrency.sleep(0.04 if first_id == "Q1" else 0.01)
            return httpx.Response(
                200,
                json={"wbformatentities": {eid: f"<a>{eid}</a>" for eid in chunk_ids}},
                request=request,
            )
        finally:
            async with lock:
                inflight -= 1

    settings = WikidataSettings(
        _env_file=None,
        max_requests_per_second=None,
        max_concurrency=2,
        max_retries=0,
    )
    ids = [f"Q{i}" for i in range(1, 151)]  # 3 chunks of 50
    async with (
        httpx.AsyncClient(
            base_url="https://www.wikidata.org/",
            transport=httpx.MockTransport(handler),
        ) as http_client,
        WikidataClient(settings=settings, http_client=http_client) as client,
    ):
        links = await client.utilities.format_entities(ids)
        assert list(links.keys()) == ids
        assert peak == 2

        peak = 0
        links = await client.utilities.format_entities(ids, concurrency=1)
        assert list(links.keys()) == ids
        assert peak == 1

        before = len(started)
        for bad in (0, -1):
            with pytest.raises(ConfigurationError, match="concurrency"):
                await client.utilities.format_entities(ids, concurrency=bad)
        assert len(started) == before

        started.clear()
        fail_first = True
        with pytest.raises(APIError):
            await client.utilities.format_entities(ids, concurrency=1)
        assert "Q1" in started
        assert "Q101" not in started


async def test_suggestions_concurrency_order_and_cancellation():
    lock = _concurrency.Lock()
    inflight = 0
    peak = 0
    started: list[str] = []
    fail_first = False

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal inflight, peak
        chunk_props = request.url.params["properties"].split("|")
        first_prop = chunk_props[0]
        async with lock:
            started.append(first_prop)
            inflight += 1
            peak = max(peak, inflight)
        try:
            if fail_first and first_prop == "P1":
                return httpx.Response(500, text="server error", request=request)
            await _concurrency.sleep(0.04 if first_prop == "P1" else 0.01)
            return httpx.Response(
                200,
                json={
                    "search": [{"id": prop, "rating": "0.9"} for prop in chunk_props]
                },
                request=request,
            )
        finally:
            async with lock:
                inflight -= 1

    settings = WikidataSettings(
        _env_file=None,
        max_requests_per_second=None,
        max_concurrency=2,
        max_retries=0,
    )
    prop_ids = [f"P{i}" for i in range(1, 151)]  # 3 chunks of 50
    async with (
        httpx.AsyncClient(
            base_url="https://www.wikidata.org/",
            transport=httpx.MockTransport(handler),
        ) as http_client,
        WikidataClient(settings=settings, http_client=http_client) as client,
    ):
        suggestions = await client.utilities.suggestions(property_ids=prop_ids)
        assert [s.id for s in suggestions] == prop_ids
        assert peak == 2

        peak = 0
        suggestions = await client.utilities.suggestions(
            property_ids=prop_ids, concurrency=1
        )
        assert [s.id for s in suggestions] == prop_ids
        assert peak == 1

        before = len(started)
        for bad in (0, -1):
            with pytest.raises(ConfigurationError, match="concurrency"):
                await client.utilities.suggestions(
                    property_ids=prop_ids, concurrency=bad
                )
        assert len(started) == before

        started.clear()
        fail_first = True
        with pytest.raises(APIError):
            await client.utilities.suggestions(property_ids=prop_ids, concurrency=1)
        assert "P1" in started
        assert "P101" not in started


async def test_check_constraints_concurrency_order_and_cancellation():
    lock = _concurrency.Lock()
    inflight = 0
    peak = 0
    started: list[str] = []
    fail_first = False

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal inflight, peak
        chunk_ids = request.url.params["id"].split("|")
        first_id = chunk_ids[0]
        async with lock:
            started.append(first_id)
            inflight += 1
            peak = max(peak, inflight)
        try:
            if fail_first and first_id == "Q1":
                return httpx.Response(500, text="server error", request=request)
            await _concurrency.sleep(0.04 if first_id == "Q1" else 0.01)
            table = {eid: {"claims": {"P31": [CHECKED]}} for eid in chunk_ids}
            return httpx.Response(
                200,
                json={"wbcheckconstraints": table},
                request=request,
            )
        finally:
            async with lock:
                inflight -= 1

    settings = WikidataSettings(
        _env_file=None,
        max_requests_per_second=None,
        max_concurrency=2,
        max_retries=0,
    )
    ids = [f"Q{i}" for i in range(1, 151)]  # 3 chunks of 50
    async with (
        httpx.AsyncClient(
            base_url="https://www.wikidata.org/",
            transport=httpx.MockTransport(handler),
        ) as http_client,
        WikidataClient(settings=settings, http_client=http_client) as client,
    ):
        report = await client.utilities.check_constraints(ids)
        assert list(report.keys()) == ids
        assert peak == 2

        peak = 0
        report = await client.utilities.check_constraints(ids, concurrency=1)
        assert list(report.keys()) == ids
        assert peak == 1

        before = len(started)
        for bad in (0, -1):
            with pytest.raises(ConfigurationError, match="concurrency"):
                await client.utilities.check_constraints(ids, concurrency=bad)
        assert len(started) == before

        started.clear()
        fail_first = True
        with pytest.raises(APIError):
            await client.utilities.check_constraints(ids, concurrency=1)
        assert "Q1" in started
        assert "Q101" not in started
