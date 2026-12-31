"""Tests for the Markdown report generator."""

import json
import re
from pathlib import Path

from bibliofabric_monitor.report import (
    CLIENT_OUTCOME_LABELS,
    OUTCOME_LABELS,
    STUCK_INCONCLUSIVE_RUNS,
    VERDICT_LABELS,
    VERDICT_TERMS,
    build_report,
    quirk_anchor,
)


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
    intermittent: bool = False,
    status: int = 200,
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
            "intermittent": intermittent,
            "client_outcome": client_outcome,
            "expected_client_outcome": "client_guarded",
            "matched_expectations": True,
            "details": {"attempt_0": {"status": status}},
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
    assert "## The battery probes" in index
    assert "## Downloads" in index
    assert "Bad filter value (P1)" in index
    page = (out / "api" / "openalex.md").read_text(encoding="utf-8")
    assert "openalex.parent-works-subwork" in page
    assert "| Guarded |" in page
    assert "curl -sS" in page
    assert '"attempt_0"' in page
    assert "not stored (license)" in page
    assert (out / "glossary.md").is_file()


def test_build_report_keeps_an_api_whose_credential_is_absent(tmp_path: Path) -> None:
    """The docs deploy has no secrets; an API measured with one keeps its page."""
    store = tmp_path / "store"
    _write_run(
        store,
        "with-token",
        started="2026-12-23T03:00:00+00:00",
        outcome="reproduced",
        client_outcome="client_guarded",
        with_compare=False,
        sha=None,
        api="nasads",
    )
    out = tmp_path / "docs" / "monitor"
    build_report(store / "runs", out)
    assert (out / "api" / "nasads.md").is_file()
    assert "[nasads](api/nasads.md)" in (out / "index.md").read_text(encoding="utf-8")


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
    assert "Nothing needs action in this run." in index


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
    meta["excluded"] = {"core": "the CORE_API_KEY secret is not set"}
    run_json.write_text(json.dumps(meta), encoding="utf-8")
    out = tmp_path / "docs" / "monitor"
    build_report(store / "runs", out)
    index = (out / "index.md").read_text(encoding="utf-8")
    assert "- core was skipped because the CORE_API_KEY secret is not set." in index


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
    assert "1 finding:" in index
    assert "Workaround harmful on [openalex `openalex.parent-works-subwork`]" in index
    assert "api/openalex.md#openalex.parent-works-subwork" in index


def test_index_table_lists_apis_alphabetically_and_marks_silent(
    tmp_path: Path,
) -> None:
    """One alphabetical table; silent loss is bold; no targeted probes reads n.a."""
    store = tmp_path / "store"
    docs = tmp_path / "docs"
    _write_run(
        store,
        "gate-only",
        started="2026-12-18T04:00:00+00:00",
        outcome="reproduced",
        client_outcome="client_guarded",
        with_compare=True,
        verdict="CONFIRMED_QUIRK",
        sha=None,
        battery=True,
    )
    # dblp sits in the same run with a silent battery row and no targeted rows.
    run_dir = store / "runs" / "gate-only"
    rows = (run_dir / "results.jsonl").read_text(encoding="utf-8").rstrip("\n")
    dblp_battery = {
        "api": "dblp",
        "kind": "battery",
        "probe": "P1",
        "raw_outcome": "silent",
        "client_outcome": "client_returned_correct",
        "matched_expectations": True,
    }
    (run_dir / "results.jsonl").write_text(
        rows + "\n" + json.dumps(dblp_battery) + "\n", encoding="utf-8"
    )
    out = docs / "monitor"
    build_report(store / "runs", out)
    index = (out / "index.md").read_text(encoding="utf-8")
    table = index.split("| API |", 1)[1].split("\n\n", 1)[0]
    assert table.index("[dblp]") < table.index("[openalex]")
    dblp_row = next(line for line in table.splitlines() if "[dblp]" in line)
    assert "**Wrong answer, no error**" in dblp_row
    assert "| n.a. |" in dblp_row
    openalex_row = next(line for line in table.splitlines() if "[openalex]" in line)
    assert "1 of 1" in openalex_row


def test_defect_absent_verdict_has_its_own_label(tmp_path: Path) -> None:
    """A defect that reproduced in neither run reads Defect absent."""
    store = tmp_path / "store"
    _write_run(
        store,
        "gate-only",
        started="2026-12-18T03:00:00+00:00",
        outcome="not_reproduced",
        client_outcome="client_returned_correct",
        with_compare=True,
        verdict="INCONCLUSIVE",
        sha=None,
    )
    run_json = store / "runs" / "gate-only" / "compare" / "compare.json"
    payload = json.loads(run_json.read_text(encoding="utf-8"))
    payload["targeted"][0]["reason"] = "defect_reproduced_in_neither_run"
    run_json.write_text(json.dumps(payload), encoding="utf-8")
    out = tmp_path / "docs" / "monitor"
    build_report(store / "runs", out)
    index = (out / "index.md").read_text(encoding="utf-8")
    assert "[Defect absent](glossary.md#defect-absent)" in index
    page = (out / "api" / "openalex.md").read_text(encoding="utf-8")
    assert "Verdict versus previous run | Defect absent" in page
    glossary = (out / "glossary.md").read_text(encoding="utf-8")
    assert "### Defect absent" in glossary


def test_every_printable_label_has_a_glossary_entry(tmp_path: Path) -> None:
    """The tables, the legend and the glossary share one label set."""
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
        battery=True,
    )
    out = tmp_path / "docs" / "monitor"
    build_report(store / "runs", out)
    glossary = (out / "glossary.md").read_text(encoding="utf-8")
    labels = set(OUTCOME_LABELS.values())
    labels |= set(CLIENT_OUTCOME_LABELS.values())
    labels |= set(VERDICT_LABELS.values())
    labels.add(VERDICT_TERMS["defect_absent"].label)
    missing = sorted(label for label in labels if f"### {label}" not in glossary)
    assert missing == []


def test_report_urls_match_the_allowlist(tmp_path: Path) -> None:
    """Every link the report emits points at the site, the docs, or GitHub."""
    store = tmp_path / "store"
    _write_run(
        store,
        "nightly-20261218T030000Z",
        started="2026-12-18T03:00:00+00:00",
        outcome="reproduced",
        client_outcome="client_guarded",
        with_compare=False,
        sha=None,
    )
    _write_run(
        store,
        "nightly-20261219T030000Z",
        started="2026-12-19T03:00:00+00:00",
        outcome="reproduced",
        client_outcome="client_guarded",
        with_compare=True,
        verdict="CONFIRMED_QUIRK",
        sha="a" * 64,
    )
    pool = store / "runs" / "raw"
    pool.mkdir(parents=True)
    (pool / ("a" * 64 + ".gz")).write_bytes(b"gz")
    docs = tmp_path / "docs"
    quirks = docs / "openalex" / "upstream-quirks.md"
    quirks.parent.mkdir(parents=True)
    quirks.write_text(
        "# OpenAlex quirks\n\n## Zero results for subwork filters\n\n"
        "probe: openalex.parent-works-subwork\n",
        encoding="utf-8",
    )
    out = docs / "monitor"
    build_report(store / "runs", out)
    allowed = [
        re.compile(r"^api/[a-z0-9_]+\.md(#[A-Za-z0-9._-]+)?$"),
        re.compile(r"^(\.\./)?(glossary|open-coverage)\.md(#[a-z0-9-]+)?$"),
        re.compile(r"^\.\./\.\./[a-z0-9_]+/(upstream-quirks|index)\.md(#[a-z0-9-]+)?$"),
        re.compile(
            r"^https://github\.com/utsmok/bibliofabric/"
            r"(commit|blob|raw|tree)/(monitor-data|[0-9a-f]{40})(/[\w./-]*)?$"
        ),
    ]
    index = (out / "index.md").read_text(encoding="utf-8")
    # The baseline run has no comparison, so its row carries no compare.md link.
    assert "[`nightly-20261218T030000Z`](" not in index
    assert (
        "[`nightly-20261219T030000Z`](https://github.com/utsmok/bibliofabric"
        "/blob/monitor-data/runs/nightly-20261219T030000Z/compare/compare.md)" in index
    )
    urls: list[str] = []
    for page in sorted(out.rglob("*.md")):
        text = page.read_text(encoding="utf-8")
        assert "utsmok.github.io/bibliofabric/monitor-data" not in text
        urls.extend(re.findall(r"\]\(([^)\s]+)\)", text))
    assert urls, "the fixture must emit links"
    unknown = [url for url in urls if not any(p.match(url) for p in allowed)]
    assert unknown == []


def test_stuck_inconclusive_probes_surface_as_one_grouped_finding(
    tmp_path: Path,
) -> None:
    """A probe inconclusive for STUCK_INCONCLUSIVE_RUNS runs needs attention."""
    store = tmp_path / "store"
    for i in range(STUCK_INCONCLUSIVE_RUNS):
        _write_run(
            store,
            f"gate-{i}",
            started=f"2026-12-1{i}T03:00:00+00:00",
            outcome="inconclusive",
            client_outcome="client_na",
            with_compare=(i == STUCK_INCONCLUSIVE_RUNS - 1),
            verdict="INCONCLUSIVE",
            sha=None,
            probe="arxiv.stuck-probe",
            api="arxiv",
        )
    out = tmp_path / "docs" / "monitor"
    build_report(store / "runs", out)
    index = (out / "index.md").read_text(encoding="utf-8")
    assert (
        f"- 1 probe on 1 API has been inconclusive for the last"
        f" {STUCK_INCONCLUSIVE_RUNS} runs in a row. Likely causes:" in index
    )
    assert "| [arxiv](api/arxiv.md) | 1 | Unknown |" in index


def test_stuck_inconclusive_table_names_a_known_cause(tmp_path: Path) -> None:
    """A stuck probe with a documented cause gets that cause in the table."""
    store = tmp_path / "store"
    for i in range(STUCK_INCONCLUSIVE_RUNS):
        _write_run(
            store,
            f"gate-{i}",
            started=f"2026-12-1{i}T03:00:00+00:00",
            outcome="inconclusive",
            client_outcome="client_na",
            with_compare=(i == STUCK_INCONCLUSIVE_RUNS - 1),
            verdict="INCONCLUSIVE",
            sha=None,
            probe="hkdir.dynamic-columns",
            api="hkdir",
        )
    out = tmp_path / "docs" / "monitor"
    build_report(store / "runs", out)
    index = (out / "index.md").read_text(encoding="utf-8")
    assert (
        "| [hkdir](api/hkdir.md) | 1 | answers 204 with no body,"
        " so the count has nothing to read |" in index
    )


def test_stuck_inconclusive_table_derives_the_cause_from_the_status(
    tmp_path: Path,
) -> None:
    """A stuck probe refused with 403 reads as a key problem, not Unknown."""
    store = tmp_path / "store"
    for i in range(STUCK_INCONCLUSIVE_RUNS):
        _write_run(
            store,
            f"gate-{i}",
            started=f"2026-12-1{i}T03:00:00+00:00",
            outcome="inconclusive",
            client_outcome="client_na",
            with_compare=(i == STUCK_INCONCLUSIVE_RUNS - 1),
            verdict="INCONCLUSIVE",
            sha=None,
            probe="semanticscholar.bulk-token-repeat",
            api="semanticscholar",
            status=403,
        )
    out = tmp_path / "docs" / "monitor"
    build_report(store / "runs", out)
    index = (out / "index.md").read_text(encoding="utf-8")
    assert (
        "| [semanticscholar](api/semanticscholar.md) | 1 | answers 403,"
        " so the API key is missing or not accepted |" in index
    )


def test_intermittent_flip_is_not_a_contract_break(tmp_path: Path) -> None:
    """A flipping intermittent defect reports a flip, never a new break."""
    store = tmp_path / "store"
    _write_run(
        store,
        "flip-old",
        started="2026-12-18T03:00:00+00:00",
        outcome="not_reproduced",
        client_outcome="client_returned_correct",
        with_compare=False,
        sha=None,
        intermittent=True,
    )
    _write_run(
        store,
        "flip-new",
        started="2026-12-19T03:00:00+00:00",
        outcome="reproduced",
        client_outcome="client_returned_correct",
        with_compare=True,
        verdict="INTERMITTENT_FLIP",
        sha=None,
        intermittent=True,
    )
    out = tmp_path / "docs" / "monitor"
    build_report(store / "runs", out)
    index = (out / "index.md").read_text(encoding="utf-8")
    assert "New contract break" not in index
    api_page = (out / "api" / "openalex.md").read_text(encoding="utf-8")
    assert "| Flips between runs |" in api_page
    assert "| Reproduced in | 1 of the last 2 runs |" in api_page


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


def test_api_page_links_no_missing_quirks_page(tmp_path: Path) -> None:
    """A strict docs build fails on a link to a page that does not exist."""
    store = _seed_store(tmp_path, raw_pool_body=False)
    out = tmp_path / "docs" / "monitor"
    build_report(store / "runs", out)
    page = (out / "api" / "openalex.md").read_text(encoding="utf-8")
    assert "upstream-quirks.md" not in page
    assert "documented on the [client pages](../../openalex/index.md)." in page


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
    assert "Earlier runs for these probes" in page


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
    assert "Nothing needs action in this run." in index
    section = (
        (out / "api" / "openalex.md")
        .read_text(encoding="utf-8")
        .split("### openalex.parent-works-subwork", 1)[1]
        .split("###", 1)[0]
    )
    assert "**" not in section
