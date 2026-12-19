"""Unit tests for compare, spec offset parsing, and runner baseline caching."""

import json
from pathlib import Path
from typing import Any

import httpx

from bibliofabric_monitor.compare import VERDICT_SKIPPED, compare_runs
from bibliofabric_monitor.runner import Baseline, Runner, _run_targeted
from bibliofabric_monitor.spec import (
    ApiBattery,
    BatteryCase,
    ErrorConvention,
    Observation,
    Probe,
    ProbeContext,
    Req,
    TargetedProbe,
    case_offset,
)
from bibliofabric_monitor.specs.europepmc import _cursor_raw
from bibliofabric_monitor.specs.lobidgnd import _bogus_filter_raw
from bibliofabric_monitor.specs.nihreporter import _appl_ids_family_raw
from bibliofabric_monitor.specs.openaire import _funder_filter_raw
from bibliofabric_monitor.specs.semanticscholar import _citations_window_raw
from bibliofabric_monitor.transport import RecordingClient


def _write_run(run_dir: Path, rows: list[dict[str, Any]]) -> None:
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "run.json").write_text(
        json.dumps({"run_id": run_dir.name, "started_utc": "2026-12-06T00:00:00"}),
        encoding="utf-8",
    )
    (run_dir / "results.jsonl").write_text(
        "\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8"
    )


def test_compare_reports_missing_side_accurately_and_does_not_create_raw_dir(
    tmp_path: Path,
) -> None:
    run_a = tmp_path / "run_a"
    run_b = tmp_path / "run_b"
    row_a = {
        "api": "openalex",
        "kind": "targeted",
        "probe": "openalex.only-a",
        "raw_outcome": "reproduced",
        "client_outcome": "client_returned_correct",
    }
    row_b = {
        "api": "openalex",
        "kind": "targeted",
        "probe": "openalex.only-b",
        "raw_outcome": "reproduced",
        "client_outcome": "client_returned_correct",
    }
    _write_run(run_a, [row_a])
    _write_run(run_b, [row_b])

    diff = compare_runs(run_a, run_b)
    by_id = {entry["probe_id"]: entry for entry in diff["targeted"]}
    assert by_id["openalex.only-a"]["verdict"] == VERDICT_SKIPPED
    assert by_id["openalex.only-a"]["reason"] == "missing_in_b"
    assert by_id["openalex.only-b"]["reason"] == "missing_in_a"
    assert not (run_a / "raw").exists()
    assert not (run_b / "raw").exists()


def test_case_offset_supports_diverse_pagination_styles() -> None:
    cases = [
        ({"offset": "40"}, None, 40),
        ({"start": "100"}, None, 100),
        ({"retstart": "20"}, None, 20),
        ({"startRecord": "11"}, None, 10),
        ({"page[number]": "3", "page[size]": "50"}, None, 100),
        ({"page": "2", "pageSize": "50"}, None, 50),
        ({"p": "501", "s": "10"}, None, 5000),
        ({}, {"offset": 9980, "limit": 20}, 9980),
        ({"continue": "10000"}, None, 10000),
        ({"continue": '{"offset": 1}'}, None, None),
    ]
    for params, json_body, expected in cases:
        case = BatteryCase(
            probe=Probe.P4,
            request=Req(url="https://example.org", params=params, json=json_body),
        )
        assert case_offset(case) == expected


async def test_send_baseline_keys_post_json_and_caches_errors(
    tmp_path: Path,
) -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        payload = json.loads(request.content.decode("utf-8"))
        if payload.get("fail"):
            return httpx.Response(400, json={"total": 0})
        return httpx.Response(200, json={"total": payload["n"]})

    runner = Runner(
        run_id="test",
        suite="battery",
        out_dir=tmp_path / "run",
        env_path=tmp_path / ".env",
    )
    battery = ApiBattery(
        api="test",
        error_convention=ErrorConvention.HTTP_STATUS,
        count=lambda r: r.json()["total"],
        ids=lambda r: [],
        native_error=lambda r: None,
        echoed_page_size=lambda r: None,
        has_next_link=lambda r: False,
        cases=[],
    )
    cache: dict[Any, tuple[Baseline, str | None]] = {}
    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as http_client:
        client = RecordingClient(
            api="test",
            min_interval=0.0,
            raw_dir=tmp_path / "raw",
            sink=lambda row: None,
            user_agent="test",
            http_client=http_client,
        )
        req_a = Req(url="https://example.org/search", method="POST", json={"n": 10})
        req_b = Req(url="https://example.org/search", method="POST", json={"n": 25})
        req_err = Req(
            url="https://example.org/search", method="POST", json={"fail": True}
        )
        base_a, err_a = await runner._send_baseline(
            battery, "ref1", req_a, client, cache
        )
        base_a2, _ = await runner._send_baseline(battery, "ref2", req_a, client, cache)
        base_b, _ = await runner._send_baseline(battery, "ref3", req_b, client, cache)
        err_1 = await runner._send_baseline(battery, "ref4", req_err, client, cache)
        err_2 = await runner._send_baseline(battery, "ref5", req_err, client, cache)
    assert err_a is None
    assert base_a.count == 10 and base_a2.count == 10
    assert base_b.count == 25
    assert err_1 == err_2
    assert len(cache) == 3
    assert calls == 3  # req_a cached (1), req_b distinct (1), req_err cached (1)


async def test_targeted_repeat_preserves_partial_problem(tmp_path: Path) -> None:
    attempt = 0

    async def flaky_raw(context: ProbeContext) -> Observation:
        nonlocal attempt
        attempt += 1
        if attempt == 2:
            raise TimeoutError("timed out")
        return Observation(reproduced=True, details={"count": 1})

    probe = TargetedProbe(
        probe_id="test.flaky",
        api="test",
        item_ids=["t-1"],
        description="flaky repeat test",
        expected_upstream_defect="defect",
        raw=flaky_raw,
        repeats=2,
    )
    async with httpx.AsyncClient() as http_client:
        client = RecordingClient(
            api="test",
            min_interval=0.0,
            raw_dir=tmp_path / "raw",
            sink=lambda row: None,
            user_agent="test",
            http_client=http_client,
        )
        row = await _run_targeted(
            probe, ProbeContext(client=client, credentials={}, api="test")
        )
    assert row["reproduced"] is None
    assert row["raw_outcome"] == "inconclusive"
    assert row["details"]["problems"] == ["raw_attempt_1_TimeoutError"]


async def test_repaired_targeted_probes_classify_deterministically(
    tmp_path: Path,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "europepmc" in url:
            cursor = request.url.params.get("cursorMark")
            next_tok = "tok1" if cursor == "*" else "tok1"
            return httpx.Response(
                200,
                json={
                    "nextCursorMark": next_tok,
                    "resultList": {"result": [{"source": "MED", "id": "1"}]},
                },
            )
        if "openaire" in url:
            return httpx.Response(
                400, json={"message": "Unknown filter field: 'projects.funder'"}
            )
        if "nih.gov" in url:
            payload = json.loads(request.content.decode("utf-8"))
            if not payload["criteria"]:
                return httpx.Response(
                    200, json={"results": [{"applid": 123, "coreproject": "P1"}]}
                )
            return httpx.Response(
                200,
                json={
                    "meta": {"total": 2},
                    "results": [{"coreproject": "P1"}, {"coreproject": "P2"}],
                },
            )
        if "citations" in url:
            offset = int(request.url.params.get("offset", "0"))
            if offset >= 10000:
                # The boundary page is empty and carries no next: the walk
                # silently ends at the 10,000-edge window.
                return httpx.Response(200, json={"data": []})
            return httpx.Response(
                200,
                json={"data": [{"citingPaper": {}}] * 1000, "next": offset + 1000},
            )
        return httpx.Response(200, json={"citationCount": 24000})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        ctx = ProbeContext(
            client=RecordingClient(
                api="test",
                min_interval=0.0,
                raw_dir=tmp_path / "raw",
                sink=lambda row: None,
                user_agent="test",
                http_client=http_client,
            ),
            credentials={},
            api="test",
        )
        epmc = await _cursor_raw(ctx)
        openaire = await _funder_filter_raw(ctx)
        nih = await _appl_ids_family_raw(ctx)
        s2 = await _citations_window_raw(ctx)
    assert epmc.reproduced is True
    assert openaire.reproduced is False
    assert nih.reproduced is True
    assert s2.reproduced is True
    assert s2.details["reachable_edges"] == 10000


async def test_count_probe_without_a_readable_total_is_inconclusive(
    tmp_path: Path,
) -> None:
    """A 200 whose body carries no total says nothing about the defect."""

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="<html>maintenance</html>")

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        ctx = ProbeContext(
            client=RecordingClient(
                api="lobidgnd",
                min_interval=0.0,
                raw_dir=tmp_path / "raw",
                sink=lambda row: None,
                user_agent="test",
                http_client=http_client,
            ),
            credentials={},
            api="lobidgnd",
        )
        observation = await _bogus_filter_raw(ctx)
    assert observation.reproduced is None
