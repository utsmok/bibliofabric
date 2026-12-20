"""Findings from the monitor review folded into the moved package.

Covers the compare semantics changes (inconclusive handling, battery
client regressions, retired APIs), the crash row identity, and the
removed local identifiers (host, absolute paths).
"""

import json
from pathlib import Path

from bibliofabric_monitor.compare import (
    VERDICT_INCONCLUSIVE,
    VERDICT_INTERMITTENT_FLIP,
    VERDICT_NEW_CONTRACT_BREAK,
    VERDICT_RETIRED,
    VERDICT_WORKAROUND_HARM,
    compare_runs,
    write_comparison,
)


def _write_run(run_dir: Path, rows: list[dict[str, object]]) -> None:
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "run.json").write_text(
        json.dumps({"run_id": run_dir.name, "started_utc": "2026-12-18T00:00:00"}),
        encoding="utf-8",
    )
    (run_dir / "results.jsonl").write_text(
        "\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8"
    )


def _row(api: str, probe: str, **overrides: object) -> dict[str, object]:
    row: dict[str, object] = {
        "api": api,
        "kind": "battery",
        "probe": probe,
        "raw_outcome": "reproduced",
        "silent_kind": None,
        "client_outcome": "client_returned_correct",
        "details": {"status_code": 200},
    }
    row.update(overrides)
    return row


def test_inconclusive_raw_leg_sets_client_worse_null(tmp_path: Path) -> None:
    """A raw-inconclusive INCONCLUSIVE verdict says nothing about the client."""
    run_a = tmp_path / "a"
    run_b = tmp_path / "b"
    _write_run(
        run_a,
        [
            _row("x", "x.only-a", kind="targeted"),
            _row("x", "x.p", raw_outcome="reproduced"),
        ],
    )
    _write_run(
        run_b,
        [
            _row(
                "x",
                "x.only-a",
                kind="targeted",
                raw_outcome="inconclusive",
            ),
            _row("x", "x.p"),
        ],
    )
    diff = compare_runs(run_a, run_b)
    entry = next(e for e in diff["targeted"] if e["probe_id"] == "x.only-a")
    assert entry["verdict"] == VERDICT_INCONCLUSIVE
    assert entry["client_worse"] is None


def test_battery_client_regression_reaches_compare(tmp_path: Path) -> None:
    """A client drop with an identical raw outcome lands in client_changed."""
    run_a = tmp_path / "a"
    run_b = tmp_path / "b"
    _write_run(run_a, [_row("x", "x.p")])
    _write_run(run_b, [_row("x", "x.p", client_outcome="client_returned_silent")])
    diff = compare_runs(run_a, run_b)
    assert diff["battery_changes"] == []
    assert [(c["api"], c["probe"], c["worse"]) for c in diff["client_changed"]] == [
        ("x", "x.p", True)
    ]


def test_recovered_from_inconclusive_is_kind_marked(tmp_path: Path) -> None:
    """A pair leaving an inconclusive state is marked, not an outcome change."""
    run_a = tmp_path / "a"
    run_b = tmp_path / "b"
    _write_run(
        run_a,
        [
            _row("x", "x.p", raw_outcome="inconclusive", details={}),
            _row("x", "x.q"),
        ],
    )
    _write_run(run_b, [_row("x", "x.p"), _row("x", "x.q")])
    diff = compare_runs(run_a, run_b)
    assert [c["kind"] for c in diff["battery_changes"]] == [
        "recovered_from_inconclusive"
    ]
    assert [c["kind"] for c in diff["client_changed"]] == []


def test_battery_client_change_on_inconclusive_raw_is_not_worse(
    tmp_path: Path,
) -> None:
    """A client raise on a rate-limited (inconclusive) row is not a regression."""
    run_a = tmp_path / "a"
    run_b = tmp_path / "b"
    _write_run(run_a, [_row("x", "x.p", raw_outcome="inconclusive")])
    _write_run(
        run_b,
        [_row("x", "x.p", raw_outcome="inconclusive", client_outcome="client_raised")],
    )
    diff = compare_runs(run_a, run_b)
    assert [c["worse"] for c in diff["client_changed"]] == [None]


def test_intermittent_probe_return_switch_is_not_a_regression(tmp_path: Path) -> None:
    """On an intermittent defect only a raise counts as a worse client."""
    run_a = tmp_path / "a"
    run_b = tmp_path / "b"
    _write_run(
        run_a,
        [
            _row("x", "x.flaky", kind="targeted", intermittent=True),
            _row("x", "x.raises", kind="targeted", intermittent=True),
        ],
    )
    _write_run(
        run_b,
        [
            _row(
                "x",
                "x.flaky",
                kind="targeted",
                intermittent=True,
                client_outcome="client_returned_silent",
            ),
            _row(
                "x",
                "x.raises",
                kind="targeted",
                intermittent=True,
                client_outcome="client_raised",
            ),
        ],
    )
    verdicts = {e["probe_id"]: e for e in compare_runs(run_a, run_b)["targeted"]}
    assert verdicts["x.flaky"]["client_worse"] is False
    assert verdicts["x.raises"]["client_worse"] is True


def test_intermittent_defect_flip_is_not_a_contract_break(
    tmp_path: Path,
) -> None:
    """A flipping intermittent defect reports the flip, not a new break."""
    run_a = tmp_path / "a"
    run_b = tmp_path / "b"
    _write_run(
        run_a,
        [
            _row(
                "x",
                "x.flaky",
                kind="targeted",
                intermittent=True,
                raw_outcome="not_reproduced",
            ),
            _row("x", "x.stable", kind="targeted", raw_outcome="not_reproduced"),
        ],
    )
    _write_run(
        run_b,
        [
            _row("x", "x.flaky", kind="targeted", intermittent=True),
            _row("x", "x.stable", kind="targeted"),
        ],
    )
    verdicts = {e["probe_id"]: e for e in compare_runs(run_a, run_b)["targeted"]}
    assert verdicts["x.flaky"]["verdict"] == VERDICT_INTERMITTENT_FLIP
    # Without the intermittent mark the same flip is a contract break.
    assert verdicts["x.stable"]["verdict"] == VERDICT_NEW_CONTRACT_BREAK


def test_retired_api_reads_as_retired_not_workaround_harm(tmp_path: Path) -> None:
    """An API whose every battery row is 410 reads as retired, not a verdict."""
    run_a = tmp_path / "a"
    run_b = tmp_path / "b"
    gone = [
        _row("ukrigtr", "ukrigtr.p1", details={"status_code": 410}),
        _row("ukrigtr", "ukrigtr.p2", details={"status_code": 410}),
    ]
    _write_run(
        run_a,
        gone + [_row("ukrigtr", "ukrigtr.only-a", kind="targeted")],
    )
    _write_run(
        run_b,
        gone
        + [
            _row(
                "ukrigtr",
                "ukrigtr.only-a",
                kind="targeted",
                raw_outcome="inconclusive",
            )
        ],
    )
    diff = compare_runs(run_a, run_b)
    entry = next(e for e in diff["targeted"] if e["probe_id"] == "ukrigtr.only-a")
    assert entry["verdict"] == VERDICT_RETIRED
    assert entry["reason"] == "every battery request answered 410"
    assert entry["client_worse"] is None


def test_retired_rule_needs_all_rows_410(tmp_path: Path) -> None:
    """One non-410 battery row keeps the API in normal comparison."""
    run_a = tmp_path / "a"
    run_b = tmp_path / "b"
    _write_run(
        run_a,
        [
            _row("y", "y.only", kind="targeted"),
            _row("y", "y.p1", details={"status_code": 410}),
            _row("y", "y.p2", client_outcome="client_error_untyped"),
        ],
    )
    _write_run(
        run_b,
        [
            _row(
                "y",
                "y.only",
                kind="targeted",
                raw_outcome="honored",
                client_outcome="client_returned_silent",
            ),
            _row("y", "y.p1", details={"status_code": 410}),
            _row("y", "y.p2", client_outcome="client_error_untyped"),
        ],
    )
    diff = compare_runs(run_a, run_b)
    entry = next(e for e in diff["targeted"] if e["probe_id"] == "y.only")
    assert entry["verdict"] == VERDICT_WORKAROUND_HARM


def test_compare_payload_and_markdown_carry_no_local_paths(
    tmp_path: Path,
) -> None:
    """run refs hold run ids only, and the markdown repeats no path."""
    run_a = tmp_path / "run-a-20261218"
    run_b = tmp_path / "run-b-20261218"
    _write_run(run_a, [_row("x", "x.p")])
    _write_run(run_b, [_row("x", "x.p", client_outcome="client_returned_silent")])
    payload, _ = write_comparison(run_a, run_b, tmp_path)
    text = json.dumps(payload)
    assert str(tmp_path) not in text
    assert "path" not in payload["run_a"]
    markdown = (tmp_path / "compare.md").read_text(encoding="utf-8")
    assert str(tmp_path) not in markdown
    assert "Client outcome changes" in markdown


def test_retired_control_row_verdict_is_retired(tmp_path: Path) -> None:
    """A targeted row whose control request answered 410 never reads as fixed."""
    run_a = tmp_path / "a"
    run_b = tmp_path / "b"
    _write_run(
        run_a,
        [
            _row(
                "ukrigtr",
                "ukrigtr.comma-facet",
                kind="targeted",
                raw_outcome="reproduced",
            )
        ],
    )
    _write_run(
        run_b,
        [
            _row(
                "ukrigtr", "ukrigtr.comma-facet", kind="targeted", raw_outcome="retired"
            )
        ],
    )
    diff = compare_runs(run_a, run_b)
    entry = next(e for e in diff["targeted"] if e["probe_id"] == "ukrigtr.comma-facet")
    assert entry["verdict"] == VERDICT_RETIRED
    assert entry["reason"] == "api retired (410 control response)"
    assert entry["client_worse"] is None
