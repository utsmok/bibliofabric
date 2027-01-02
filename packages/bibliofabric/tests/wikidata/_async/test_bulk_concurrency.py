"""Concurrency regression tests for Wikidata bulk methods."""

import httpx
import pytest

from bibliofabric import APIError, ConfigurationError, ValidationError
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


def _entity_record(entity_id: str) -> dict[str, object]:
    return {"id": entity_id, "type": "item", "labels": {}, "descriptions": {}}


async def test_iterate_ids_concurrency_order_and_failures():
    lock = _concurrency.Lock()
    inflight = 0
    peak = 0
    started: list[str] = []
    # One missing stub per chunk so failures ordering is verified across windows.
    missing_stubs = {"Q10", "Q60", "Q110", "Q160", "Q210"}

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal inflight, peak
        chunk_ids = request.url.params["ids"].split("|")
        first_id = chunk_ids[0]
        async with lock:
            started.append(first_id)
            inflight += 1
            peak = max(peak, inflight)
        try:
            # Delay earlier chunks longer so later chunks finish first.
            delay = 0.04 if first_id in {"Q1", "Q201"} else 0.01
            await _concurrency.sleep(delay)
            entities = {
                eid: (
                    {"id": eid, "missing": ""}
                    if eid in missing_stubs
                    else _entity_record(eid)
                )
                for eid in chunk_ids
            }
            return httpx.Response(
                200,
                json={"entities": entities, "success": 1},
                request=request,
            )
        finally:
            async with lock:
                inflight -= 1

    settings = WikidataSettings(
        _env_file=None,
        max_requests_per_second=None,
        max_concurrency=4,
        max_retries=0,
    )
    ids = [f"Q{i}" for i in range(1, 251)]  # 5 chunks of 50 -> 2 windows (4 + 1)
    expected_valid = [eid for eid in ids if eid not in missing_stubs]
    expected_missing = [eid for eid in ids if eid in missing_stubs]

    async with (
        httpx.AsyncClient(
            base_url="https://www.wikidata.org/",
            transport=httpx.MockTransport(handler),
        ) as http_client,
        WikidataClient(settings=settings, http_client=http_client) as client,
    ):
        # Eager validation of non-positive concurrency before iterating.
        before = len(started)
        for bad in (0, -1):
            with pytest.raises(ConfigurationError, match="concurrency"):
                client.entities.iterate_ids(ids, concurrency=bad)
        assert len(started) == before

        failures: list[ValidationError] = []
        result = [
            entity.id
            async for entity in client.entities.iterate_ids(
                ids, on_error="skip", failures=failures
            )
        ]
        assert result == expected_valid
        assert peak > 1
        assert [f.raw["id"] for f in failures if isinstance(f.raw, dict)] == (
            expected_missing
        )
        assert all(isinstance(f, ValidationError) for f in failures)

        # Explicit concurrency=1 override runs serially.
        peak = 0
        failures_serial: list[ValidationError] = []
        result_serial = [
            entity.id
            async for entity in client.entities.iterate_ids(
                ids, concurrency=1, on_error="skip", failures=failures_serial
            )
        ]
        assert result_serial == expected_valid
        assert peak == 1
        assert [f.raw["id"] for f in failures_serial if isinstance(f.raw, dict)] == (
            expected_missing
        )


async def test_iterate_ids_bisects_dirty_chunk_under_skip():
    lock = _concurrency.Lock()
    inflight = 0
    peak = 0
    waves = 0
    ids = [f"Q{i}" for i in range(1, 51)]
    missing = {f"Q{i}" for i in range(5, 51, 5)}  # 10 unknown IDs in one 50-ID chunk

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal inflight, peak, waves
        chunk_ids = request.url.params["ids"].split("|")
        async with lock:
            if inflight == 0:
                waves += 1
            inflight += 1
            peak = max(peak, inflight)
        try:
            await _concurrency.sleep(0.02)
            for eid in chunk_ids:
                if eid in missing:
                    return httpx.Response(
                        200,
                        json={
                            "error": {
                                "code": "no-such-entity",
                                "info": f'Could not find an entity with the ID "{eid}".',
                                "id": eid,
                            }
                        },
                        request=request,
                    )
            entities = {eid: _entity_record(eid) for eid in chunk_ids}
            return httpx.Response(
                200,
                json={"entities": entities, "success": 1},
                request=request,
            )
        finally:
            async with lock:
                inflight -= 1

    settings = WikidataSettings(
        _env_file=None,
        max_requests_per_second=None,
        max_concurrency=4,
        max_retries=0,
    )
    async with (
        httpx.AsyncClient(
            base_url="https://www.wikidata.org/",
            transport=httpx.MockTransport(handler),
        ) as http_client,
        WikidataClient(settings=settings, http_client=http_client) as client,
    ):
        failures: list[ValidationError] = []
        result = [
            entity.id
            async for entity in client.entities.iterate_ids(
                ids, on_error="skip", failures=failures
            )
        ]

    expected_valid = [eid for eid in ids if eid not in missing]
    assert result == expected_valid
    assert len(failures) == len(missing)
    assert all(isinstance(f, ValidationError) for f in failures)
    assert {f.raw["id"] for f in failures if isinstance(f.raw, dict)} == missing
    assert peak > 1
    # Linear single-ID retries would take 11 sequential waves; bisection takes far fewer.
    assert waves < 11


async def test_iterate_ids_early_break_skips_later_windows():
    lock = _concurrency.Lock()
    requested_first_ids: list[str] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        chunk_ids = request.url.params["ids"].split("|")
        async with lock:
            requested_first_ids.append(chunk_ids[0])
        entities = {eid: _entity_record(eid) for eid in chunk_ids}
        return httpx.Response(
            200,
            json={"entities": entities, "success": 1},
            request=request,
        )

    settings = WikidataSettings(
        _env_file=None,
        max_requests_per_second=None,
        max_concurrency=4,
        max_retries=0,
    )
    ids = [f"Q{i}" for i in range(1, 501)]  # 10 chunks -> windows of 4, 4, 2
    async with (
        httpx.AsyncClient(
            base_url="https://www.wikidata.org/",
            transport=httpx.MockTransport(handler),
        ) as http_client,
        WikidataClient(settings=settings, http_client=http_client) as client,
    ):
        seen: list[str] = []
        async for entity in client.entities.iterate_ids(ids):
            seen.append(entity.id)
            if len(seen) == 1:
                break

    assert seen == ["Q1"]
    assert set(requested_first_ids) == {"Q1", "Q51", "Q101", "Q151"}
    assert "Q201" not in requested_first_ids
