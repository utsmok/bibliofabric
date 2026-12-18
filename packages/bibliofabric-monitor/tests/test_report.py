"""Tests for the Markdown report generator."""

import json
from pathlib import Path

from bibliofabric_monitor.report import build_report, quirk_anchor


def _write_run(
    store: Path,
    run_id: str,
    *,
    started: str,
    outcome: str,
    client_outcome: str,
    with_compare: bool,
    sha: str | None,
    verdict: str | None = None,
    api: str = "openalex",
    probe: str = "openalex.parent-works-subwork",
    battery: bool = False,
    with_request: bool = True,
) -> None:
    run_dir = store / "runs" / run_id
    run_dir.mkdir(parents=True)
    meta = {
        "run_id": run_id,
        "suite": "all",
        "started_utc": started,
        "ended_utc": started,
        "host": "test",
        "monitor_version": "0.1.0",
        "bibliofabric_version": "0.20.0",
        "bibliofabric_git_sha": "0123456789abcdef0123456789abcdef01234567",
        "python_version": "3.12",
    }
    (run_dir / "run.json").write_text(json.dumps(meta), encoding="utf-8")
    rows: list[dict[str, object]] = [
        {
            "api": api,
            "kind": "targeted",
            "probe": probe,
            "raw_outcome": outcome,
            "reproduced": outcome == "reproduced",
            "client_outcome": client_outcome,
            "expected_client_outcome": "client_guarded",
            "matched_expectations": True,
            "details": {"attempt_0": {"status": 200}},
            "description": "Zero results for a subwork filter.",
            "item_ids": ["IT-001"],
        }
    ]
    if battery:
        rows.append(
            {
                "api": api,
                "kind": "battery",
                "probe": "P1",
                "raw_outcome": "honored",
                "client_outcome": "client_returned_correct",
                "matched_expectations": True,
                "notes": "invalid date filter",
            }
        )
    (run_dir / "results.jsonl").write_text(
        "\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8"
    )
    if with_request:
        request = {
            "api": api,
            "ref": f"{probe}.raw",
            "attempt": 1,
            "method": "GET",
            "url": "https://api.openalex.org/works",
            "params": {
                "filter": "parent_works.link_type:subwork",
                "api_key": "[REDACTED]",
            },
            "status": 200,
            "elapsed_ms": 210,
            "size": 1200,
            "sha256": sha,
        }
        (run_dir / "requests.jsonl").write_text(
            json.dumps(request) + "\n", encoding="utf-8"
        )
    if with_compare:
        compare_dir = run_dir / "compare"
        compare_dir.mkdir()
        resolved = verdict or (
            "CONFIRMED_QUIRK" if outcome == "reproduced" else "UPSTREAM_FIXED"
        )
        payload = {
            "targeted": [
                {
                    "probe_id": probe,
                    "api": api,
                    "verdict": resolved,
                    "reason": "as documented",
                    "client_worse": False,
                }
            ],
            "battery_changes": [],
            "client_changed": [],
        }
        (compare_dir / "compare.json").write_text(json.dumps(payload), encoding="utf-8")


def _seed_store(tmp_path: Path, *, raw_pool_body: bool) -> Path:
    store = tmp_path / "store"
    _write_run(
        store,
        "gate-old",
        started="2026-12-17T03:00:00+00:00",
        outcome="reproduced",
        client_outcome="client_guarded",
        with_compare=False,
        sha=None,
    )
    _write_run(
        store,
        "gate-new",
        started="2026-12-18T03:00:00+00:00",
        outcome="not_reproduced",
        client_outcome="client_guarded",
        with_compare=True,
        sha="f" + "0" * 63,
    )
    if raw_pool_body:
        pool = store / "runs" / "raw"
        pool.mkdir(parents=True)
        (pool / ("f" + "0" * 63 + ".gz")).write_bytes(b"gz")
    return store


def _mkdocs_with_names(tmp_path: Path) -> None:
    (tmp_path / "mkdocs.yml").write_text(
        "nav:\n"
        "  - Clients:\n"
        "      - OpenAlex:\n"
        "          - Quick start: openalex/index.md\n",
        encoding="utf-8",
    )


def test_build_report_writes_pages(tmp_path: Path) -> None:
    store = _seed_store(tmp_path, raw_pool_body=False)
    docs = tmp_path / "docs"
    out = docs / "monitor"
    build_report(store / "runs", out)
    index = (out / "index.md").read_text(encoding="utf-8")
    assert "# Contract monitor report" in index
    assert "gate-new" in index
    assert "Fixed upstream on [openalex `openalex.parent-works-subwork`]" in index
    assert "[openalex](api/openalex.md)" in index
    assert "## What the battery probes test" in index
    assert "## Downloads" in index
    page = (out / "api" / "openalex.md").read_text(encoding="utf-8")
    assert "openalex.parent-works-subwork" in page
    assert "| Guarded |" in page
    assert "curl -sS" in page
    assert '"attempt_0"' in page
    assert "not stored (license)" in page
    assert (out / "glossary.md").is_file()


def test_status_sentence_reports_clean_run(tmp_path: Path) -> None:
    """A run with no problem verdicts leads with the clean status note."""
    store = tmp_path / "store"
    _write_run(
        store,
        "gate-only",
        started="2026-12-18T03:00:00+00:00",
        outcome="reproduced",
        client_outcome="client_guarded",
        with_compare=True,
        verdict="CONFIRMED_QUIRK",
        sha=None,
    )
    out = tmp_path / "docs" / "monitor"
    build_report(store / "runs", out)
    index = (out / "index.md").read_text(encoding="utf-8")
    assert "**No bibliofabric regression in this run.**" in index


def test_excluded_apis_show_their_reason(tmp_path: Path) -> None:
    """run.json stores exclusions as {api: reason}; the reason must show."""
    store = tmp_path / "store"
    _write_run(
        store,
        "gate-only",
        started="2026-12-18T03:00:00+00:00",
        outcome="reproduced",
        client_outcome="client_guarded",
        with_compare=True,
        sha=None,
    )
    run_json = store / "runs" / "gate-only" / "run.json"
    meta = json.loads(run_json.read_text(encoding="utf-8"))
    meta["excluded"] = {"core": "no credential configured: CORE_API_KEY is missing"}
    run_json.write_text(json.dumps(meta), encoding="utf-8")
    out = tmp_path / "docs" / "monitor"
    build_report(store / "runs", out)
    index = (out / "index.md").read_text(encoding="utf-8")
    assert "- core: no credential configured: CORE_API_KEY is missing" in index


def test_status_sentence_lists_findings(tmp_path: Path) -> None:
    """Workaround harmful lands in the findings list with a probe link."""
    store = tmp_path / "store"
    _write_run(
        store,
        "gate-only",
        started="2026-12-18T03:00:00+00:00",
        outcome="not_reproduced",
        client_outcome="client_returned_silent",
        with_compare=True,
        verdict="WORKAROUND_HARM",
        sha=None,
    )
    out = tmp_path / "docs" / "monitor"
    build_report(store / "runs", out)
    index = (out / "index.md").read_text(encoding="utf-8")
    assert "**1 finding in this run.**" in index
    assert "Workaround harmful on [openalex `openalex.parent-works-subwork`]" in index
    assert "api/openalex.md#openalex.parent-works-subwork" in index


def test_problems_sort_before_clean_apis(tmp_path: Path) -> None:
    """An API with a problem row sorts before clean APIs, then by name."""
    store = tmp_path / "store"
    docs = tmp_path / "docs"
    _write_run(
        store,
        "gate-only-a",
        started="2026-12-18T03:00:00+00:00",
        outcome="inconclusive",
        client_outcome="client_na",
        with_compare=True,
        verdict="CONFIRMED_QUIRK",
        sha=None,
        api="arxiv",
        probe="arxiv.clean-probe",
        battery=True,
    )
    _write_run(
        store,
        "gate-only-b",
        started="2026-12-18T04:00:00+00:00",
        outcome="reproduced",
        client_outcome="client_returned_correct",
        with_compare=True,
        verdict="WORKAROUND_HARM",
        sha=None,
        api="openalex",
        probe="openalex.problem-probe",
        battery=True,
    )
    # arxiv lives in the same latest run, with no problem verdict.
    run_dir = store / "runs" / "gate-only-b"
    rows = (run_dir / "results.jsonl").read_text(encoding="utf-8").rstrip("\n")
    clean = {
        "api": "arxiv",
        "kind": "targeted",
        "probe": "arxiv.clean-probe",
        "raw_outcome": "reproduced",
        "client_outcome": "client_guarded",
        "matched_expectations": True,
    }
    (run_dir / "results.jsonl").write_text(
        rows + "\n" + json.dumps(clean) + "\n", encoding="utf-8"
    )
    compare_path = run_dir / "compare" / "compare.json"
    payload = json.loads(compare_path.read_text(encoding="utf-8"))
    payload["targeted"].append(
        {
            "probe_id": "arxiv.clean-probe",
            "api": "arxiv",
            "verdict": "CONFIRMED_QUIRK",
            "reason": "as documented",
            "client_worse": False,
        }
    )
    compare_path.write_text(json.dumps(payload), encoding="utf-8")
    out = docs / "monitor"
    build_report(store / "runs", out)
    index = (out / "index.md").read_text(encoding="utf-8")
    table = index.split("| API |", 1)[1].split("\n\n", 1)[0]
    assert table.index("[openalex]") < table.index("[arxiv]")


def test_display_names_come_from_mkdocs_nav(tmp_path: Path) -> None:
    store = tmp_path / "store"
    docs = tmp_path / "docs"
    _mkdocs_with_names(tmp_path)
    _write_run(
        store,
        "gate-only",
        started="2026-12-18T03:00:00+00:00",
        outcome="reproduced",
        client_outcome="client_guarded",
        with_compare=True,
        verdict="CONFIRMED_QUIRK",
        sha=None,
    )
    out = docs / "monitor"
    build_report(store / "runs", out)
    index = (out / "index.md").read_text(encoding="utf-8")
    assert "[OpenAlex](api/openalex.md)" in index
    page = (out / "api" / "openalex.md").read_text(encoding="utf-8")
    assert page.startswith("# OpenAlex\n")


def test_empty_evidence_says_so(tmp_path: Path) -> None:
    """A probe with no recorded request gets a sentence, not an empty box."""
    store = tmp_path / "store"
    _write_run(
        store,
        "gate-only",
        started="2026-12-18T03:00:00+00:00",
        outcome="reproduced",
        client_outcome="client_guarded",
        with_compare=True,
        sha=None,
        probe="openalex.client-only-probe",
        with_request=False,
    )
    out = tmp_path / "docs" / "monitor"
    build_report(store / "runs", out)
    page = (out / "api" / "openalex.md").read_text(encoding="utf-8")
    assert "No bare request was recorded for this probe" in page


def test_quirk_anchor_and_body_link(tmp_path: Path) -> None:
    store = _seed_store(tmp_path, raw_pool_body=True)
    docs = tmp_path / "docs"
    quirks = docs / "openalex" / "upstream-quirks.md"
    quirks.parent.mkdir(parents=True)
    quirks.write_text(
        "# OpenAlex quirks\n\n"
        "## Zero results for subwork filters\n\n"
        "The filter returns zero rows. probe: openalex.parent-works-subwork\n",
        encoding="utf-8",
    )
    out = docs / "monitor"
    build_report(store / "runs", out)
    page = (out / "api" / "openalex.md").read_text(encoding="utf-8")
    assert (
        "(../../openalex/upstream-quirks.md#zero-results-for-subwork-filters)" in page
    )
    assert f"runs/raw/{'f' + '0' * 63}.gz" in page
    assert "Earlier runs for this probe" in page


def test_quirk_anchor_missing_page_is_none(tmp_path: Path) -> None:
    assert quirk_anchor(tmp_path, "openalex", "openalex.x") is None


def test_inconclusive_is_neutral_not_failure(tmp_path: Path) -> None:
    store = tmp_path / "store"
    _write_run(
        store,
        "gate-only",
        started="2026-12-18T03:00:00+00:00",
        outcome="inconclusive",
        client_outcome="client_na",
        with_compare=True,
        verdict="INCONCLUSIVE",
        sha=None,
    )
    out = tmp_path / "docs" / "monitor"
    build_report(store / "runs", out)
    index = (out / "index.md").read_text(encoding="utf-8")
    assert "**No bibliofabric regression in this run.**" in index
    section = (
        (out / "api" / "openalex.md")
        .read_text(encoding="utf-8")
        .split("### openalex.parent-works-subwork", 1)[1]
        .split("###", 1)[0]
    )
    assert "**" not in section
