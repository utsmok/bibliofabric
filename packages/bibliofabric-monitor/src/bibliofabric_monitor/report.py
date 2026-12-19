"""Generate the browsable Markdown report from a run store.

The report answers one question first: is there a bibliofabric
regression in this run? Everything else on the index page serves that
answer: a status sentence, the findings that need attention, the
per-API table, and the run history. The per-API pages give the probe
facts; the glossary defines every label used on the other pages.

Labels are plain words used consistently everywhere; the underlying
enum values stay in the JSON payloads.
"""

import json
import re
import shlex
from collections import Counter
from collections.abc import Mapping
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from bibliofabric_monitor.compare import (
    VERDICT_CONFIRMED_QUIRK,
    VERDICT_INCONCLUSIVE,
    VERDICT_MITIGATION_REGRESSION,
    VERDICT_NEW_CONTRACT_BREAK,
    VERDICT_RETIRED,
    VERDICT_SKIPPED,
    VERDICT_UPSTREAM_FIXED,
    VERDICT_WORKAROUND_HARM,
)
from bibliofabric_monitor.registry import ApiSpec, discover

try:
    import yaml
except ImportError:  # pragma: no cover - mkdocs env always has yaml
    yaml = None

DEFAULT_DATA_BASE_URL = "https://utsmok.github.io/bibliofabric/monitor-data"

#: Human labels for every enum value the report prints. One name per
#: thing; the glossary carries one anchor per label.
OUTCOME_LABELS = {
    "reproduced": "Reproduced",
    "not_reproduced": "Not reproduced",
    "retired": "API retired",
    "honored": "Honored",
    "body_signalled": "Body error",
    "signalled_clamp": "Clamped",
    "silent": "Silent loss",
    "inconclusive": "Inconclusive",
    "conformant_native": "Native error body",
    "conformant_status": "Error status",
    "documented_status": "Documented answer",
    "no_quota_signal": "No quota headers",
    "quota_signalled": "Quota headers",
    "not_applicable": "n.a.",
    "client_returned_correct": "Correct",
    "client_guarded": "Guarded",
    "client_returned_silent": "Silent loss",
    "client_raised": "Raised",
    "client_error_untyped": "Crashed",
    "client_na": "n.a.",
    None: "n.a.",
}

VERDICT_LABELS = {
    VERDICT_CONFIRMED_QUIRK: "Quirk still present",
    VERDICT_MITIGATION_REGRESSION: "Client regressed",
    VERDICT_UPSTREAM_FIXED: "Fixed upstream",
    VERDICT_NEW_CONTRACT_BREAK: "New contract break",
    VERDICT_WORKAROUND_HARM: "Workaround harmful",
    VERDICT_RETIRED: "API retired",
    VERDICT_INCONCLUSIVE: "Inconclusive",
    VERDICT_SKIPPED: "Skipped",
}

#: What each battery probe tests; the P code is the stable short name.
PROBE_LABELS = {
    "P1": "Bad filter value",
    "P2": "Unknown filter field",
    "P3": "Oversized page",
    "P4": "Past-window offset",
    "P5": "Missing ID",
    "P6": "Quota headers",
}

VERDICT_ORDER = [
    VERDICT_WORKAROUND_HARM,
    VERDICT_MITIGATION_REGRESSION,
    VERDICT_NEW_CONTRACT_BREAK,
    VERDICT_UPSTREAM_FIXED,
    VERDICT_CONFIRMED_QUIRK,
    VERDICT_RETIRED,
    VERDICT_INCONCLUSIVE,
    VERDICT_SKIPPED,
]

#: Verdicts that mean someone should look at the run.
_PROBLEM_VERDICTS = {
    VERDICT_WORKAROUND_HARM,
    VERDICT_MITIGATION_REGRESSION,
    VERDICT_NEW_CONTRACT_BREAK,
}

_GLOSSARY = """# Monitor glossary

Every label the report prints, in one place. The JSON payloads on the
data branch keep the underlying enum values.

## Battery outcomes

The battery sends six bare requests per API and reads the answer raw,
before the client library sees it.

### Reproduced

The documented defect happened. For a quirk probe this is the expected,
honest answer; it is not a failure of the client.

### Honored

The API answered the request exactly as asked.

### Signalled in body

A 200 answer whose body reports an error. The API spoke, but outside
HTTP status codes.

### Clamp signalled

The API cut the page size and said so in the answer.

### Documented answer

The probe answer carried the HTTP status the spec records as this
API's stable known behavior, for example the 500 that lobidgnd answers
for a missing id where other APIs answer 404. The row records the
quirk instead of reading inconclusive every night; a different status
shows up as an outcome change.

### Silent data loss

The API cut or dropped data and said nothing. This is the worst bare
outcome: the client cannot defend against what it cannot see.

### Inconclusive

The transport could not answer (timeout, 429, 5xx after one retry), or
the answer shape defeats the extractor. Inconclusive says nothing about
the contract and never counts as a change.

## Client outcomes

What the bibliofabric client did with the same answer.

### Correct answer

The client returned the data the API sent.

### Guarded

The client raised a typed error before or instead of returning bad
data.

### Silent data loss

The client returned fewer or wrong items than the API sent, without
saying so.

### Raised an error

The client raised a typed error for an answer it could not use.

### Crashed

The client raised an exception outside its typed error contract. This
is always a bibliofabric bug.

## Verdicts

How the targeted probe changed between this run and the previous one.

### Quirk still present

The documented defect reproduced in both runs. Normal for a documented
quirk; the client is expected to guard it.

### Fixed upstream

The defect no longer reproduces. Check whether the client-side
workaround can be removed.

### Workaround harmful

The defect is gone but the client outcome got worse: the workaround now
hurts. This is a bibliofabric regression and fails the release gate.

### Client regressed

The defect persists and the client outcome got worse. This is a
bibliofabric regression and fails the release gate.

### New contract break

The defect reproduces now and did not before. Upstream changed; the
gate fails only when the client also got worse.

### API retired

The API itself is gone: a control request answered HTTP 410, or every
bare battery request did. The defect verdict and the client expectations
do not apply, and the comparison carries no regression. Migrate the
probes to the API's replacement.

### Skipped

The probe could not be compared: missing from one run.
"""


def _label(value: Any) -> str:
    """The human label for an outcome enum value."""
    return OUTCOME_LABELS.get(value, str(value) if value else "n.a.")


def _verdict_label(verdict: str) -> str:
    return VERDICT_LABELS.get(verdict, verdict)


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line
    ]


class RunData:
    """One loaded run directory with its results, requests, and compare."""

    def __init__(self, run_dir: Path) -> None:
        self.dir = run_dir
        self.meta: dict[str, Any] = json.loads(
            (run_dir / "run.json").read_text(encoding="utf-8")
        )
        self.results = _read_jsonl(run_dir / "results.jsonl")
        self.requests = _read_jsonl(run_dir / "requests.jsonl")
        self.requests_by_ref: dict[str, list[dict[str, Any]]] = {}
        for row in self.requests:
            self.requests_by_ref.setdefault(str(row["ref"]), []).append(row)
        compare_path = run_dir / "compare" / "compare.json"
        self.compare: dict[str, Any] = (
            json.loads(compare_path.read_text(encoding="utf-8"))
            if compare_path.is_file()
            else {}
        )
        self.compare_by_probe = {
            entry["probe_id"]: entry for entry in self.compare.get("targeted", [])
        }

    @property
    def run_id(self) -> str:
        """The run's stable id."""
        return str(self.meta["run_id"])

    @property
    def published(self) -> bool:
        """Whether the run lives on the monitor-data branch (nightly runs)."""
        return self.run_id.startswith("nightly-")

    def requests_for_probe(self, probe_id: str) -> list[dict[str, Any]]:
        """Return recorded requests whose ref belongs to one probe."""
        exact = self.requests_by_ref.get(f"{probe_id}.raw", [])
        if exact:
            return exact
        return [
            row
            for ref, rows in sorted(self.requests_by_ref.items())
            if ref.startswith(f"{probe_id}.")
            for row in rows
        ]

    def body_link(self, sha: str | None, raw_pool: Path) -> str | None:
        """Return the stored body file name when one exists for the hash."""
        if not sha:
            return None
        for base in (raw_pool, self.dir / "raw"):
            if (base / f"{sha}.gz").is_file():
                return f"{sha}.gz"
        return None


def load_runs(runs_dir: Path) -> list[RunData]:
    """Load every run directory under ``runs_dir``, oldest first."""
    if not runs_dir.is_dir():
        return []
    runs = [
        RunData(path)
        for path in sorted(runs_dir.iterdir())
        if path.is_dir() and (path / "run.json").is_file()
    ]
    runs.sort(key=lambda run: str(run.meta.get("started_utc") or run.run_id))
    return runs


def _github_slug(text: str) -> str:
    slug = re.sub(r"[^\w\- ]", "", text.lower())
    return re.sub(r" ", "-", slug)


def quirk_anchor(docs_dir: Path, api: str, probe_id: str) -> str | None:
    """Return the anchor of the quirk section citing ``probe_id``."""
    page = docs_dir / api / "upstream-quirks.md"
    if not page.is_file():
        return None
    text = page.read_text(encoding="utf-8")
    for heading in re.finditer(r"^(#{2,4})\s+(.+?)\s*$", text, re.MULTILINE):
        nxt = text.find("\n#", heading.end())
        block = text[heading.end() : (nxt if nxt >= 0 else len(text))]
        if f"probe: {probe_id}" in block:
            return _github_slug(heading.group(2))
    return None


def _curl_command(row: Mapping[str, Any]) -> str:
    parts = ["curl", "-sS"]
    url = str(row.get("url"))
    params = row.get("params") or {}
    if params:
        url = f"{url}?{urlencode(params, doseq=True)}"
    for name, value in sorted((row.get("headers") or {}).items()):
        if name.lower() in ("host", "content-length", "accept-encoding"):
            continue
        parts += ["-H", f"{name}: {value}"]
    parts.append(shlex.quote(url))
    return " ".join(parts)


def _probe_evidence(
    run: RunData,
    probe_id: str,
    raw_pool: Path,
    raw_base_url: str,
) -> str:
    """The collapsed request evidence for one probe, or why it is empty."""
    rows = run.requests_for_probe(probe_id)
    if not rows:
        return (
            "No bare request was recorded for this probe. The probe either"
            " answered from its client leg alone or was skipped before"
            " sending."
        )
    lines = ["<details>", "<summary>Request evidence</summary>", ""]
    for row in rows:
        stored = run.body_link(row.get("sha256"), raw_pool)
        body = (
            f"[`{str(row.get('sha256'))[:12]}`]({raw_base_url}/runs/raw/{stored})"
            if stored
            else "not stored (license)"
        )
        lines += [
            f"`{row['ref']}` (attempt {row.get('attempt')})",
            "",
            f"- {row.get('method')} `{row.get('url')}`",
            f"- status {row.get('status')}, {row.get('elapsed_ms')} ms,"
            f" {row.get('size')} bytes",
            f"- body sha256 `{row.get('sha256')}`: {body}",
        ]
        if row.get("problem"):
            lines.append(f"- problem: {row['problem']}")
        if row.get("excerpt"):
            lines += ["", "```", str(row["excerpt"]), "```"]
        lines += [
            "",
            "Replay the bare request:",
            "",
            "```bash",
            _curl_command(row),
            "```",
            "",
        ]
    lines += ["</details>", ""]
    return "\n".join(lines)


def _trend_table(
    api: str, targeted_rows: list[dict[str, Any]], history: list[RunData]
) -> list[str]:
    past_rows = [
        (
            past,
            [
                r
                for r in past.results
                if r.get("api") == api
                and r.get("kind") == "targeted"
                and str(r.get("probe")) in {t.get("probe") for t in targeted_rows}
            ],
        )
        for past in history[:-1][-DEFAULT_TREND_RUNS:]
    ]
    past_rows = [(past, rows) for past, rows in past_rows if rows]
    if not past_rows:
        return []
    lines = [
        "Earlier runs for this probe (upstream behavior / client behavior):",
        "",
        "| Run | " + " | ".join(str(r.get("probe")) for r in targeted_rows) + " |",
        "|---" * (len(targeted_rows) + 1) + "|",
    ]
    for past, rows in past_rows:
        by_probe = {str(r.get("probe")): r for r in rows}
        cells = []
        for t in targeted_rows:
            row = by_probe.get(str(t.get("probe")))
            if row is None:
                cells.append("n.a.")
            else:
                cells.append(
                    f"{_label(row.get('raw_outcome'))} / {_label(row.get('client_outcome'))}"
                )
        started = str(past.meta.get("started_utc"))
        lines.append(f"| {started[:10]} {started[11:16]} | " + " | ".join(cells) + " |")
    lines.append("")
    return lines


DEFAULT_TREND_RUNS = 8


def _commit_link(meta: Mapping[str, Any]) -> str:
    sha = meta.get("bibliofabric_git_sha")
    if not sha:
        return str(meta.get("bibliofabric_version") or "unknown version")
    return f"[`{str(sha)[:7]}`](https://github.com/utsmok/bibliofabric/commit/{sha})"


def _load_display_names(docs_dir: Path) -> dict[str, str]:
    """Map each API id to its nav display name ("Crossref", ...).

    Reads the mkdocs nav (Clients section); falls back to the id when
    mkdocs.yml or yaml is unavailable, so the report never fails on it.
    """
    names: dict[str, str] = {}
    if yaml is None:
        return names
    try:
        mk = docs_dir.parent / "mkdocs.yml"
        if not mk.is_file():
            return names
        nav = (yaml.safe_load(mk.read_text(encoding="utf-8")) or {}).get("nav") or []
        for entry in nav:
            if not isinstance(entry, dict) or "Clients" not in entry:
                continue
            clients = entry["Clients"]
            if not isinstance(clients, list):
                break
            for client in clients:
                if not isinstance(client, dict):
                    continue
                for display, pages in client.items():
                    if not isinstance(pages, list):
                        continue
                    for page in pages:
                        if not isinstance(page, dict):
                            continue
                        for target in page.values():
                            api = str(target).split("/", 1)[0]
                            names.setdefault(api, str(display))
    except ImportError:
        pass
    return names


def _probe_id_anchor(run: RunData, api: str, probe_id: str) -> str:
    """Link text target for one probe section on its API page."""
    return f"api/{api}.md#{probe_id}"


def _battery_row_by_probe(run: RunData, api: str) -> dict[str, dict[str, Any]]:
    return {
        str(r.get("probe")): r
        for r in run.results
        if r.get("api") == api and r.get("kind") == "battery"
    }


def _api_problems(run: RunData, api: str) -> list[str]:
    """One-line problems for an API that the index should surface."""
    problems: list[str] = []
    for row in run.results:
        if row.get("api") != api:
            continue
        if row.get("kind") == "api_crash":
            problems.append(f"crashed during the run ({row.get('reason')})")
    for entry in run.compare.get("targeted", []):
        if entry.get("api") != api:
            continue
        verdict = str(entry.get("verdict"))
        if verdict in _PROBLEM_VERDICTS:
            problems.append(
                f"{_verdict_label(verdict).lower()} on `{entry.get('probe_id')}`"
                f" ({entry.get('reason')})"
            )
    problems.extend(
        f"client behavior got worse on battery probe {change.get('probe')}"
        for change in run.compare.get("client_changed", [])
        if change.get("api") == api and change.get("worse")
    )
    problems.extend(
        f"silent data loss on battery probe {row.get('probe')}"
        if row.get("raw_outcome") == "silent"
        else f"client silently lost data on battery probe {row.get('probe')}"
        for row in run.results
        if row.get("api") == api
        and row.get("kind") == "battery"
        and (
            row.get("raw_outcome") == "silent"
            or row.get("client_outcome") == "client_returned_silent"
        )
    )
    return problems


def _index_page(
    run: RunData,
    history: list[RunData],
    raw_base_url: str,
    included_specs: Mapping[str, int],
    display_names: Mapping[str, str],
) -> str:
    meta = run.meta
    # The per-API table needs the width the page table of contents takes.
    lines = ["---", "hide:", "  - toc", "---", "", "# Contract monitor report", ""]
    started = str(meta["started_utc"])
    ended = meta.get("ended_utc")
    lines += [
        f"Latest run `{run.run_id}`, started {started[:16].replace('T', ' ')} UTC,"
        f" finished {str(ended)[:16].replace('T', ' ')} UTC."
        if ended
        else f"Latest run `{run.run_id}`, started {started[:16].replace('T', ' ')} UTC.",
        "",
        f"bibliofabric {meta.get('bibliofabric_version')} at commit"
        f" {_commit_link(meta)}, monitor {meta.get('monitor_version')}."
        f" {len(run.requests)} requests against {len(included_specs)} APIs.",
        "",
    ]
    excluded = meta.get("excluded") or []
    present = meta.get("credentials_present") or []
    if present:
        lines += [f"Credentials present: {', '.join(str(n) for n in present)}.", ""]
    elif excluded:
        lines += ["No credentials were set for this run.", ""]

    # Status sentence and findings: the answer to "is anything wrong?"
    findings = _findings(run, included_specs, display_names)
    if findings:
        lines += [
            f"**{len(findings)} finding{'' if len(findings) == 1 else 's'} in this run.** A bibliofabric"
            " regression or an upstream change needs a look.",
            "",
        ]
        lines += [f"- {finding}" for finding in findings]
        lines += [""]
    else:
        lines += [
            "**No bibliofabric regression in this run.** Every targeted"
            " probe compared clean and no client behavior moved for the"
            " worse. Inconclusive probes are transport noise, not"
            " findings; see the table below.",
            "",
        ]

    apis = sorted(
        {str(r.get("api")) for r in run.results} & set(included_specs),
        key=lambda api: (not _api_problems(run, api), api),
    )
    lines += ["## Per-API results", ""]
    lines += [
        "Columns show the bare upstream behavior of each battery probe;"
        " hover a heading for the P code. [Legend](#what-the-battery-probes-test).",
        "",
    ]
    lines += [
        "| API | "
        + " | ".join(PROBE_LABELS[probe] for probe in PROBE_LABELS)
        + " | Targeted |",
        "|---" * 8 + "|",
    ]
    for api in apis:
        name = display_names.get(api, api)
        battery = _battery_row_by_probe(run, api)
        cells = []
        for probe in PROBE_LABELS:
            row = battery.get(probe)
            cells.append(_label(row.get("raw_outcome")) if row else "n.a.")
        targeted = [
            r
            for r in run.results
            if r.get("api") == api and r.get("kind") == "targeted"
        ]
        reproduced = sum(1 for r in targeted if r.get("raw_outcome") == "reproduced")
        lines.append(
            f"| [{name}](api/{api}.md) | "
            + " | ".join(cells)
            + f" | {reproduced} of {len(targeted)} |"
        )
    lines += [""]

    lines += _legend_section()
    lines += _verdict_counts_section(run)
    if excluded:
        lines += ["## Excluded APIs", ""]
        # run.json stores {api: reason}; older runs stored a list of names.
        if isinstance(excluded, Mapping):
            lines += [f"- {api}: {reason}" for api, reason in sorted(excluded.items())]
        else:
            lines += [f"- {entry}" for entry in excluded]
        lines += [""]

    lines += _history_section(run, history)
    lines += _downloads_section(run, raw_base_url)
    lines += [
        f"The monitor covers {len(included_specs)} APIs with"
        f" {sum(included_specs.values())} targeted probes; every covered"
        " API also runs the six-probe battery. See the"
        " [glossary](glossary.md) for what each label means, and"
        " [open coverage](open-coverage.md) for what the monitor does not"
        " probe yet.",
        "",
    ]
    return "\n".join(lines)


def _findings(
    run: RunData,
    included_specs: Mapping[str, int],
    display_names: Mapping[str, str],
) -> list[str]:
    """The needs-attention lines: regressions, upstream changes, crashes."""
    findings: list[str] = []
    seen_apis: set[str] = set()
    for row in run.results:
        if row.get("kind") == "api_crash":
            api = str(row.get("api"))
            seen_apis.add(api)
            findings.append(
                f"[{display_names.get(api, api)}]({_probe_id_anchor(run, api, 'api_crash')})"
                " crashed during the run; everything after the crash is"
                f" missing ({row.get('reason')})."
            )
    for entry in run.compare.get("targeted", []):
        verdict = str(entry.get("verdict"))
        if verdict not in _PROBLEM_VERDICTS and verdict != VERDICT_UPSTREAM_FIXED:
            continue
        api = str(entry.get("api"))
        probe_id = str(entry.get("probe_id"))
        name = display_names.get(api, api)
        why = {
            VERDICT_WORKAROUND_HARM: (
                "the defect is fixed upstream but the client outcome got"
                " worse, so the guard now hurts"
            ),
            VERDICT_MITIGATION_REGRESSION: (
                "the defect persists and the client outcome got worse"
            ),
            VERDICT_NEW_CONTRACT_BREAK: (
                "the defect reproduces now and did not before; the client"
                " may not guard it yet"
            ),
            VERDICT_UPSTREAM_FIXED: (
                "the defect no longer reproduces; check whether the client"
                " workaround can be removed"
            ),
        }[verdict]
        findings.append(
            f"{_verdict_label(verdict)} on"
            f" [{name} `{probe_id}`]({_probe_id_anchor(run, api, probe_id)}):"
            f" {why}."
        )
    for change in run.compare.get("client_changed", []):
        if not change.get("worse"):
            continue
        api = str(change.get("api"))
        name = display_names.get(api, api)
        findings.append(
            f"Client behavior got worse on"
            f" [{name} battery probe {change.get('probe')}]"
            f"(api/{api}.md#battery-results):"
            f" {_label((change.get('a') or {}).get('client_outcome'))} became"
            f" {_label((change.get('b') or {}).get('client_outcome'))}."
        )
    return findings


def _legend_section() -> list[str]:
    return [
        "## What the battery probes test",
        "",
        "Good outcomes answer as asked or say what changed. Silent data"
        " loss means the API dropped data without a word; it is the one"
        " bare outcome the client cannot defend against. Inconclusive is"
        " transport noise and never counts as a change.",
        "",
        "| Column | The probe sends | A good answer |",
        "|---|---|---|",
        "| Bad filter value (P1) | an invalid value for a typed filter | an error, or zero hits with a clear total |",
        "| Unknown filter field (P2) | a misspelled filter key | an error that names the bad key |",
        "| Oversized page (P3) | ten times the documented page size | a full page, or a cut page the answer signals |",
        "| Past-window offset (P4) | an offset past the documented window | an empty or cut page that says so |",
        "| Missing ID (P5) | a well-formed ID that does not exist | a clear not-found |",
        "| Quota headers (P6) | an ordinary request | quota headers (descriptive only) |",
        "",
        "See the [glossary](glossary.md) for the outcome and verdict vocabulary.",
        "",
    ]


def _verdict_counts_section(run: RunData) -> list[str]:
    verdicts = Counter(str(e["verdict"]) for e in run.compare.get("targeted", []))
    if not verdicts:
        return []
    lines = [
        "## Comparison versus the previous run",
        "",
        "| Verdict | Probes |",
        "|---|---|",
    ]
    lines.extend(
        f"| [{_verdict_label(verdict)}](glossary.md"
        f"#{_github_slug(_verdict_label(verdict))}) | {verdicts[verdict]} |"
        for verdict in VERDICT_ORDER
        if verdicts.get(verdict)
    )
    battery_changes = [
        c
        for c in run.compare.get("battery_changes", [])
        if c.get("kind") != "recovered_from_inconclusive"
    ]
    recovered = len(run.compare.get("battery_changes", [])) - len(battery_changes)
    lines += [""]
    if battery_changes:
        lines += [
            f"{len(battery_changes)} battery probe(s) changed bare behavior"
            " upstream where the client mirrors the API; these are printed,"
            " not gate failures."
        ]
    if recovered:
        lines += [
            f"{recovered} probe(s) recovered from an earlier inconclusive"
            " state; recovery is not a change."
        ]
    client_changes = run.compare.get("client_changed", [])
    if client_changes:
        worse = sum(1 for c in client_changes if c.get("worse"))
        lines += [
            f"Client behavior moved on {len(client_changes)} battery"
            f" probe(s), {worse} for the worse."
        ]
    elif battery_changes or recovered:
        lines += ["No client behavior moved between the two runs."]
    lines += [""]
    return lines


DATA_BASE = "https://utsmok.github.io/bibliofabric/monitor-data"


def _history_section(run: RunData, history: list[RunData]) -> list[str]:
    lines = [
        "## Run history",
        "",
        "| When | Run | bibliofabric | Quirks reproduced | Verdicts versus previous |",
        "|---|---|---|---|---|",
    ]
    for past in reversed(history[-12:]):
        started = str(past.meta.get("started_utc"))
        verdict_summary = ", ".join(
            f"{_verdict_label(v)} {n}"
            for v, n in sorted(
                Counter(
                    str(e["verdict"]) for e in past.compare.get("targeted", [])
                ).items(),
                key=lambda item: -item[1],
            )
        )
        reproduced = sum(
            1
            for r in past.results
            if r.get("kind") == "targeted" and r.get("raw_outcome") == "reproduced"
        )
        run_cell = f"`{past.run_id}`"
        if past.published:
            run_cell = (
                f"[`{past.run_id}`]({DATA_BASE}/runs/{past.run_id}/compare/compare.md)"
            )
        lines.append(
            f"| {started[:10]} {started[11:16]} | {run_cell} "
            f"| {past.meta.get('bibliofabric_version')} "
            f"| {reproduced} | {verdict_summary or 'first run'} |"
        )
    lines += [
        "",
        "Verdict counts use the same labels as the table above; the full comparison lives in each run's `compare.md` on the data branch.",
        "",
    ]
    return lines


def _downloads_section(run: RunData, data_base_url: str) -> list[str]:
    lines = [
        "## Downloads",
        "",
        "Run records live on the `monitor-data` branch of this repository"
        " and are served as raw files: one `run.json`, `results.jsonl`,"
        " `requests.jsonl`, and `summary.json` per run, plus `compare.json`"
        " for every comparison. The report pages link only to runs that the"
        " nightly job published; a local run stays on the machine that"
        " produced it.",
        "",
    ]
    if not run.published:
        lines += [
            f"This report shows local run `{run.run_id}`, which is not on"
            " the data branch, so the links below would 404 and are left"
            " out. Run the monitor nightly to publish a store.",
            "",
        ]
        return lines
    for name in ("run.json", "results.jsonl", "requests.jsonl", "summary.json"):
        lines.append(f"- [{name}]({data_base_url}/runs/{run.run_id}/{name})")
    if run.compare:
        lines.append(
            f"- [compare.json]({data_base_url}/runs/{run.run_id}/compare/compare.json)"
        )
    lines += [""]
    return lines


def _summary_sentence(run: RunData, api: str) -> str:
    targeted = [
        r for r in run.results if r.get("api") == api and r.get("kind") == "targeted"
    ]
    verdict_counts = Counter()
    for row in targeted:
        entry = run.compare_by_probe.get(str(row.get("probe")))
        if entry:
            verdict_counts[str(entry["verdict"])] += 1
    parts = []
    parts.extend(
        (
            f"{verdict_counts[verdict]} {_verdict_label(verdict).lower()}"
            if verdict_counts[verdict] > 1
            else f"1 {_verdict_label(verdict).lower()}"
        )
        for verdict in VERDICT_ORDER
        if verdict_counts.get(verdict)
    )
    battery = [
        r for r in run.results if r.get("api") == api and r.get("kind") == "battery"
    ]
    silent = any(
        r.get("raw_outcome") == "silent"
        or r.get("client_outcome") == "client_returned_silent"
        for r in battery
    )
    battery_part = (
        "Battery: silent data loss on at least one probe."
        if silent
        else "Battery: no silent data loss."
    )
    count = f"{len(targeted)} targeted probe" + ("s" if len(targeted) != 1 else "")
    targeted_part = (
        f"{count}: {', '.join(parts)}." if parts else f"{count}, none compared yet."
    )
    return f"{targeted_part} {battery_part}"


def _expected_defect(spec: ApiSpec | None, probe_id: str | None) -> str | None:
    """The spec's documented upstream defect text for one targeted probe."""
    if spec is None or not probe_id:
        return None
    for probe in spec.targeted:
        if probe.probe_id == probe_id and probe.expected_upstream_defect:
            return probe.expected_upstream_defect
    return None


def _api_page(
    run: RunData,
    api: str,
    docs_dir: Path,
    raw_pool: Path,
    raw_base_url: str,
    history: list[RunData],
    spec: ApiSpec | None = None,
    display_name: str | None = None,
) -> str:
    battery_rows = [
        r for r in run.results if r.get("api") == api and r.get("kind") == "battery"
    ]
    targeted_rows = [
        r for r in run.results if r.get("api") == api and r.get("kind") == "targeted"
    ]
    request_count = sum(1 for r in run.requests if r.get("api") == api)
    crash_rows = [
        r for r in run.results if r.get("api") == api and r.get("kind") == "api_crash"
    ]
    name = display_name or api
    lines = [f"# {name}", ""]
    lines += [_summary_sentence(run, api), ""]
    lines += [
        f"Run `{run.run_id}`, started {str(run.meta['started_utc'])[:16].replace('T', ' ')}"
        f" UTC, bibliofabric {run.meta.get('bibliofabric_version')} at commit"
        f" {_commit_link(run.meta)}. {request_count} recorded requests this run.",
        "",
    ]
    if spec is not None:
        lines += [
            f"Requests within the battery are at least"
            f" {spec.battery.min_interval:g} s apart.",
            "",
        ]
    if crash_rows:
        lines += [
            '!!! danger "The API crashed during this run"',
            "",
            f"Reason: `{crash_rows[0].get('reason')}`. Everything after the"
            " crash for this API is missing from the run.",
            "",
        ]
    lines += [
        f"[Upstream quirks](../../{api}/upstream-quirks.md) and the"
        f" [client documentation](../../{api}/index.md) describe this API's"
        " contract.",
        "",
    ]

    lines += ["## Battery results", ""]
    lines += [
        "Each row is one bare request and what the client made of the same"
        " answer. Labels: [glossary](../glossary.md).",
        "",
        "| Probe (P code) | Upstream behavior | Client behavior | As expected |",
        "|---|---|---|---|",
    ]
    notes: list[tuple[str, str]] = []
    for row in sorted(battery_rows, key=lambda r: str(r.get("probe"))):
        probe = str(row.get("probe"))
        matched = row.get("matched_expectations")
        expected = "Yes" if matched else ("No" if matched is not None else "n.a.")
        lines.append(
            f"| {PROBE_LABELS.get(probe, probe)} ({probe}) "
            f"| {_label(row.get('raw_outcome'))} "
            f"| {_label(row.get('client_outcome'))} | {expected} |"
        )
        if row.get("notes"):
            notes.append((probe, str(row["notes"])))
    lines += [""]
    if notes:
        lines += ["Notes:", ""]
        lines += [f"1. {text}" for _, text in notes]
        lines += [""]

    lines += ["## Targeted probes", ""]
    for row in targeted_rows:
        probe_id = str(row.get("probe"))
        verdict_entry = run.compare_by_probe.get(probe_id)
        anchor = quirk_anchor(docs_dir, api, probe_id)
        quirk_link = (
            f"[documented quirk](../../{api}/upstream-quirks.md#{anchor})"
            if anchor
            else None
        )
        lines += [f'<a id="{probe_id}"></a>', "", f"### {probe_id}", ""]
        if row.get("description"):
            lines += [str(row["description"]), ""]
        verdict = None
        if verdict_entry:
            verdict = str(verdict_entry["verdict"])
        verdict_cell = _verdict_label(verdict) if verdict else "n.a."
        if verdict in _PROBLEM_VERDICTS:
            verdict_cell = f"**{verdict_cell}**"
        facts = [
            (
                "Upstream behavior",
                _label(row.get("raw_outcome")),
            ),
            ("bibliofabric behavior", _label(row.get("client_outcome"))),
            (
                "Expected",
                _label(row.get("expected_client_outcome"))
                if row.get("expected_client_outcome")
                else "stated in the quirk docs",
            ),
            ("Verdict versus previous run", verdict_cell),
        ]
        if quirk_link:
            facts.append(("Documented quirk", quirk_link))
        if row.get("item_ids"):
            facts.append(("Item ids", ", ".join(row["item_ids"])))
        lines += ["| | |", "|---|---|"]
        lines += [f"| {key} | {value} |" for key, value in facts]
        lines += [""]
        defect = _expected_defect(spec, probe_id)
        if defect:
            lines += [f"> Documented upstream defect: `{defect}`", ""]
        if row.get("client_note"):
            lines += [str(row["client_note"]), ""]
        if row.get("details"):
            lines += [
                "<details>",
                "<summary>Classified details</summary>",
                "",
                "```json",
                json.dumps(row["details"], indent=1, sort_keys=True),
                "```",
                "",
                "</details>",
                "",
            ]
        lines.append(_probe_evidence(run, probe_id, raw_pool, raw_base_url))
    lines += _trend_table(api, targeted_rows, history)
    return "\n".join(lines)


def build_report(
    runs_dir: Path,
    out_dir: Path,
    *,
    raw_base_url: str = DEFAULT_DATA_BASE_URL,
) -> Path:
    """Write the Markdown report for the newest run into ``out_dir``.

    ``out_dir`` is the ``docs/monitor`` folder; quirk pages are found one
    level above it. Returns the output directory.
    """
    history = load_runs(runs_dir)
    if not history:
        raise FileNotFoundError(f"no run directories with run.json under {runs_dir}")
    run = history[-1]
    docs_dir = out_dir.parent
    raw_pool = runs_dir / "raw"
    api_dir = out_dir / "api"
    api_dir.mkdir(parents=True, exist_ok=True)
    specs = discover()
    included_specs = {name: len(spec.targeted) for name, spec in specs.items()}
    display_names = _load_display_names(docs_dir)
    (out_dir / "index.md").write_text(
        _index_page(run, history, raw_base_url, included_specs, display_names),
        encoding="utf-8",
    )
    (out_dir / "glossary.md").write_text(_GLOSSARY, encoding="utf-8")
    apis = {str(r.get("api")) for r in run.results} & set(included_specs)
    for api in sorted(apis):
        (api_dir / f"{api}.md").write_text(
            _api_page(
                run,
                api,
                docs_dir,
                raw_pool,
                raw_base_url,
                history,
                specs.get(api),
                display_names.get(api),
            ),
            encoding="utf-8",
        )
    return out_dir
