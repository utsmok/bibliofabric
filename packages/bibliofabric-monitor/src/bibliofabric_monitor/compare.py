"""Compare two runs: targeted verdicts and battery outcome changes.

Targeted probes join across runs on their stable ``probe_id``. Verdicts:

- CONFIRMED_QUIRK: the defect reproduced in both runs.
- UPSTREAM_FIXED: it reproduced in run A but not in run B, and the client
  outcome did not get worse.
- WORKAROUND_HARM: the defect disappeared upstream but the client outcome
  got worse in run B; the library's workaround for the old quirk now
  mishandles the fixed behavior.
- MITIGATION_REGRESSION: the defect persists in both runs while the client
  outcome got worse.
- NEW_CONTRACT_BREAK: the defect did not reproduce in run A but did in run B.
- INCONCLUSIVE: either run is inconclusive, or the defect reproduced in
  neither run, so the comparison says nothing.
- SKIPPED: either run lacks the probe.

"Worse" client outcomes: CLIENT_RETURNED_CORRECT or CLIENT_GUARDED dropping
to CLIENT_RETURNED_SILENT, CLIENT_RAISED, or CLIENT_ERROR_UNTYPED; and
CLIENT_RAISED dropping to CLIENT_ERROR_UNTYPED. On a probe marked
``intermittent``, a switch between CLIENT_RETURNED_CORRECT and
CLIENT_RETURNED_SILENT is not worse, and a switch between reproduced and
not reproduced is a flip the host is expected to make, not a verdict on
the client.
"""

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from bibliofabric_monitor.classify import ClientOutcome
from bibliofabric_monitor.storage import RunStore

VERDICT_CONFIRMED_QUIRK = "CONFIRMED_QUIRK"
VERDICT_UPSTREAM_FIXED = "UPSTREAM_FIXED"
VERDICT_WORKAROUND_HARM = "WORKAROUND_HARM"
VERDICT_MITIGATION_REGRESSION = "MITIGATION_REGRESSION"
VERDICT_NEW_CONTRACT_BREAK = "NEW_CONTRACT_BREAK"
VERDICT_INTERMITTENT_FLIP = "INTERMITTENT_FLIP"
VERDICT_RETIRED = "RETIRED"
VERDICT_INCONCLUSIVE = "INCONCLUSIVE"
VERDICT_SKIPPED = "SKIPPED"

_GOOD_CLIENT = frozenset(
    {
        ClientOutcome.CLIENT_RETURNED_CORRECT.value,
        ClientOutcome.CLIENT_GUARDED.value,
    }
)
_BAD_CLIENT = frozenset(
    {
        ClientOutcome.CLIENT_RETURNED_SILENT.value,
        ClientOutcome.CLIENT_RAISED.value,
        ClientOutcome.CLIENT_ERROR_UNTYPED.value,
    }
)
#: Client outcomes of a call that returned; on an intermittent defect a
#: switch between them follows the upstream answer, not the library.
_RETURNED = frozenset(
    {
        ClientOutcome.CLIENT_RETURNED_CORRECT.value,
        ClientOutcome.CLIENT_RETURNED_SILENT.value,
    }
)


def _load_run(run_dir: Path) -> dict[str, Any]:
    run_path = run_dir / "run.json"
    if not run_path.is_file():
        raise FileNotFoundError(
            f"{run_dir} has no run.json; not a monitor run directory"
        )
    meta = json.loads(run_path.read_text(encoding="utf-8"))
    results_path = run_dir / "results.jsonl"
    results = (
        [
            json.loads(line)
            for line in results_path.read_text(encoding="utf-8").splitlines()
            if line
        ]
        if results_path.is_file()
        else []
    )
    return {"meta": meta, "results": results}


def compare_runs(run_a_dir: Path, run_b_dir: Path) -> dict[str, Any]:
    """Compare two run directories and return the compare.json payload."""
    run_a = _load_run(run_a_dir)
    run_b = _load_run(run_b_dir)
    battery_changes = _battery_changes(run_a["results"], run_b["results"])
    client_changed = _battery_client_changes(run_a["results"], run_b["results"])
    targeted = _targeted_verdicts(run_a["results"], run_b["results"])
    return {
        "generated_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "run_a": _run_ref(run_a),
        "run_b": _run_ref(run_b),
        "battery_changes": battery_changes,
        "client_changed": client_changed,
        "targeted": targeted,
    }


def _run_ref(run: dict[str, Any]) -> dict[str, Any]:
    """Run identity for compare.json; no local paths leave the machine."""
    meta = run["meta"]
    return {
        "run_id": meta.get("run_id"),
        "started_utc": meta.get("started_utc"),
        "bibliofabric_version": meta.get("bibliofabric_version"),
        "bibliofabric_git_sha": meta.get("bibliofabric_git_sha"),
    }


def _index(
    results: list[dict[str, Any]], kind: str
) -> dict[tuple[str, str], dict[str, Any]]:
    index: dict[tuple[str, str], dict[str, Any]] = {}
    for row in results:
        api = row.get("api")
        probe = row.get("probe")
        if row.get("kind") == kind and isinstance(api, str) and isinstance(probe, str):
            index[(api, probe)] = row
    return index


def _battery_changes(
    results_a: list[dict[str, Any]], results_b: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Raw battery outcome changes between the two runs.

    A pair where either side is inconclusive is emitted with kind
    ``recovered_from_inconclusive``: a previous transport failure
    recovering is not upstream drift, so gates and reports rank it below
    a real ``outcome_change``.
    """
    changes: list[dict[str, Any]] = []
    index_a = _index(results_a, "battery")
    index_b = _index(results_b, "battery")
    for key in sorted(set(index_a) & set(index_b)):
        row_a = index_a[key]
        row_b = index_b[key]
        outcome_a = (row_a.get("raw_outcome"), row_a.get("silent_kind"))
        outcome_b = (row_b.get("raw_outcome"), row_b.get("silent_kind"))
        if outcome_a != outcome_b:
            recovered = outcome_a[0] == "inconclusive" or outcome_b[0] == "inconclusive"
            changes.append(
                {
                    "api": key[0],
                    "probe": key[1],
                    "kind": (
                        "recovered_from_inconclusive" if recovered else "outcome_change"
                    ),
                    "a": {"raw_outcome": outcome_a[0], "silent_kind": outcome_a[1]},
                    "b": {"raw_outcome": outcome_b[0], "silent_kind": outcome_b[1]},
                }
            )
    return changes


def _battery_client_changes(
    results_a: list[dict[str, Any]], results_b: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Battery rows whose client outcome moved across the good/bad sets.

    A raw outcome can stay identical while the client outcome degrades;
    without this section such a regression never reaches the gate. When
    either raw leg is inconclusive (a transport failure or a 429 after
    retry), ``worse`` is None: the client met the same failure, and the
    change says nothing about the library.
    """
    changes: list[dict[str, Any]] = []
    index_a = _index(results_a, "battery")
    index_b = _index(results_b, "battery")
    for key in sorted(set(index_a) & set(index_b)):
        row_a = index_a[key]
        row_b = index_b[key]
        client_a = row_a.get("client_outcome")
        client_b = row_b.get("client_outcome")
        if client_a == client_b:
            continue
        inconclusive = "inconclusive" in (
            row_a.get("raw_outcome"),
            row_b.get("raw_outcome"),
        )
        changes.append(
            {
                "api": key[0],
                "probe": key[1],
                "worse": None if inconclusive else _client_worse(client_a, client_b),
                "a": {"client_outcome": client_a},
                "b": {"client_outcome": client_b},
            }
        )
    return changes


#: A battery that answers all-410 means the API was retired upstream.
RETIRED_STATUS = 410

#: The targeted raw_outcome the runner writes when a probe's control
#: request proved the API is gone.
RETIRED_RAW_OUTCOME = "retired"


def _retired_apis(results: list[dict[str, Any]]) -> set[str]:
    """APIs whose every battery row answered HTTP 410: the API is gone."""
    totals: dict[str, int] = {}
    gone: dict[str, int] = {}
    for row in results:
        if row.get("kind") != "battery":
            continue
        api = row.get("api")
        if not isinstance(api, str):
            continue
        totals[api] = totals.get(api, 0) + 1
        if row.get("details", {}).get("status_code") == RETIRED_STATUS:
            gone[api] = gone.get(api, 0) + 1
    return {api for api, total in totals.items() if gone.get(api) == total}


def _client_worse(a: str | None, b: str | None) -> bool:
    if a in _GOOD_CLIENT and b in _BAD_CLIENT:
        return True
    return (
        a == ClientOutcome.CLIENT_RAISED.value
        and b == ClientOutcome.CLIENT_ERROR_UNTYPED.value
    )


def _targeted_verdicts(
    results_a: list[dict[str, Any]], results_b: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    by_probe_a = {key[1]: row for key, row in _index(results_a, "targeted").items()}
    by_probe_b = {key[1]: row for key, row in _index(results_b, "targeted").items()}
    retired = _retired_apis(results_a) | _retired_apis(results_b)
    return [
        _verdict(probe_id, by_probe_a.get(probe_id), by_probe_b.get(probe_id), retired)
        for probe_id in sorted(set(by_probe_a) | set(by_probe_b))
    ]


def _verdict(
    probe_id: str,
    row_a: dict[str, Any] | None,
    row_b: dict[str, Any] | None,
    retired_apis: set[str] | None = None,
) -> dict[str, Any]:
    if row_a is None or row_b is None:
        missing = "a" if row_a is None else "b"
        present = row_a if row_a is not None else row_b
        return {
            "probe_id": probe_id,
            "api": present.get("api") if present else None,
            "verdict": VERDICT_SKIPPED,
            "reason": "missing_in_" + missing,
            "client_worse": None,
            "a": _side(row_a),
            "b": _side(row_b),
        }
    api = row_a.get("api")
    retired_side = (
        row_a.get("raw_outcome") == RETIRED_RAW_OUTCOME
        or row_b.get("raw_outcome") == RETIRED_RAW_OUTCOME
    )
    if retired_apis and api in retired_apis:
        return {
            "probe_id": probe_id,
            "api": api,
            "verdict": VERDICT_RETIRED,
            "reason": "every battery request answered 410",
            "client_worse": None,
            "a": _side(row_a),
            "b": _side(row_b),
        }
    if retired_side:
        return {
            "probe_id": probe_id,
            "api": api,
            "verdict": VERDICT_RETIRED,
            "reason": "api retired (410 control response)",
            "client_worse": None,
            "a": _side(row_a),
            "b": _side(row_b),
        }
    raw_a = row_a.get("raw_outcome")
    raw_b = row_b.get("raw_outcome")
    client_a = row_a.get("client_outcome")
    client_b = row_b.get("client_outcome")
    reproduced_a = raw_a == "reproduced"
    reproduced_b = raw_b == "reproduced"
    worse = _client_worse(client_a, client_b)
    if (row_a.get("intermittent") or row_b.get("intermittent")) and {
        client_a,
        client_b,
    } <= _RETURNED:
        # The client call is its own request to a host that answers the
        # defect on some requests only; the switch follows the host.
        worse = False
    if raw_a == "inconclusive" or raw_b == "inconclusive":
        verdict, reason = VERDICT_INCONCLUSIVE, "a run is inconclusive"
        # An inconclusive leg says nothing about the client either.
        worse = None
    elif not reproduced_a and not reproduced_b:
        verdict, reason = VERDICT_INCONCLUSIVE, "defect_reproduced_in_neither_run"
    elif (
        row_a.get("intermittent") or row_b.get("intermittent")
    ) and reproduced_a != reproduced_b:
        # The probe is marked intermittent, so the defect is expected to
        # flip with the host; the switch is not an upstream change.
        verdict, reason = (
            VERDICT_INTERMITTENT_FLIP,
            "intermittent defect flipped between the runs",
        )
    elif reproduced_a and reproduced_b:
        if worse:
            verdict, reason = (
                VERDICT_MITIGATION_REGRESSION,
                "defect persists; client outcome got worse",
            )
        else:
            verdict, reason = VERDICT_CONFIRMED_QUIRK, "defect reproduced in both runs"
    elif reproduced_a and not reproduced_b:
        if worse:
            verdict, reason = (
                VERDICT_WORKAROUND_HARM,
                "defect fixed upstream; client outcome got worse",
            )
        else:
            verdict, reason = VERDICT_UPSTREAM_FIXED, "defect no longer reproduces"
    else:
        verdict, reason = VERDICT_NEW_CONTRACT_BREAK, "defect newly reproduces"
    return {
        "probe_id": probe_id,
        "api": row_a.get("api"),
        "verdict": verdict,
        "reason": reason,
        "client_worse": worse,
        "a": _side(row_a),
        "b": _side(row_b),
    }


def _side(row: dict[str, Any] | None) -> dict[str, Any]:
    """Extract the per-run summary of one verdict side; None fields when absent."""
    if row is None:
        return {
            "raw_outcome": None,
            "client_outcome": None,
            "matched_expectations": None,
        }
    return {
        "raw_outcome": row.get("raw_outcome"),
        "client_outcome": row.get("client_outcome"),
        "matched_expectations": row.get("matched_expectations"),
    }


def compare_markdown(payload: dict[str, Any]) -> str:
    """Render compare.json as a readable markdown report."""
    lines: list[str] = []
    lines.append("# Run comparison")
    lines.append("")
    lines.append(f"Run A: {payload['run_a']['run_id']}")
    lines.append("")
    lines.append(f"Run B: {payload['run_b']['run_id']}")
    lines.append("")
    lines.append("## Targeted probes")
    lines.append("")
    lines.append("| Probe | API | Verdict | Raw A | Raw B | Client A | Client B |")
    lines.append("|---|---|---|---|---|---|---|")
    for entry in payload["targeted"]:
        lines.extend(
            [
                "| {probe} | {api} | {verdict} | {ra} | {rb} | {ca} | {cb} |".format(
                    probe=entry["probe_id"],
                    api=entry.get("api"),
                    verdict=entry["verdict"],
                    ra=entry["a"]["raw_outcome"],
                    rb=entry["b"]["raw_outcome"],
                    ca=entry["a"]["client_outcome"],
                    cb=entry["b"]["client_outcome"],
                )
            ]
        )
    lines.append("")
    lines.append("## Battery outcome changes")
    lines.append("")
    real_changes = [
        change
        for change in payload["battery_changes"]
        if change.get("kind") != "recovered_from_inconclusive"
    ]
    recovered = len(payload["battery_changes"]) - len(real_changes)
    if recovered:
        lines.append(
            f"{recovered} probe(s) moved out of an inconclusive state; "
            "recovery is not listed as a change."
        )
        lines.append("")
    if not real_changes:
        lines.append("No battery outcome changed between the two runs.")
    else:
        lines.append("| API | Probe | Kind | Outcome A | Outcome B |")
        lines.append("|---|---|---|---|---|")
        for change in real_changes:
            a = change["a"]
            b = change["b"]
            lines.append(
                f"| {change['api']} | {change['probe']} | {change['kind']} "
                f"| {a['raw_outcome']} ({a['silent_kind']}) "
                f"| {b['raw_outcome']} ({b['silent_kind']}) |"
            )
    lines.append("")
    lines.append("## Client outcome changes")
    lines.append("")
    if not payload["client_changed"]:
        lines.append("No client outcome moved between the two runs.")
    else:
        lines.append("| API | Probe | Client A | Client B | Worse |")
        lines.append("|---|---|---|---|---|")
        lines.extend(
            f"| {change['api']} | {change['probe']} "
            f"| {change['a']['client_outcome']} "
            f"| {change['b']['client_outcome']} | {change['worse']} |"
            for change in payload["client_changed"]
        )
    lines.append("")
    return "\n".join(lines)


def write_comparison(
    run_a_dir: Path, run_b_dir: Path, out_dir: Path | None
) -> tuple[dict[str, Any], Path]:
    """Compare two runs, write compare.json and compare.md, and return the payload."""
    payload = compare_runs(run_a_dir, run_b_dir)
    store = RunStore(run_b_dir)
    target = out_dir if out_dir is not None else run_b_dir
    store.write_compare(payload, compare_markdown(payload), out_dir)
    return payload, target
