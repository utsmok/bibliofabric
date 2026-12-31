"""Generate the browsable Markdown report from a run store.

The index page answers two questions in order: did anything move that
needs a decision, and how does each API answer the standard battery. The
per-API pages carry the probe facts and the request evidence. The
glossary is generated from the same term table that the tables use, so a
label cannot appear in a table without a definition.

Data links point at the ``monitor-data`` branch on GitHub, pinned to the
fetched commit at deploy time. The branch is append-only, so a pinned
link stays valid; GitHub serves the files without consuming the Pages
site quota.
"""

import json
import re
import shlex
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from http import HTTPStatus
from itertools import chain
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from bibliofabric_monitor.compare import (
    VERDICT_CONFIRMED_QUIRK,
    VERDICT_INCONCLUSIVE,
    VERDICT_INTERMITTENT_FLIP,
    VERDICT_MITIGATION_REGRESSION,
    VERDICT_NEW_CONTRACT_BREAK,
    VERDICT_RETIRED,
    VERDICT_SKIPPED,
    VERDICT_UPSTREAM_FIXED,
    VERDICT_WORKAROUND_HARM,
)
from bibliofabric_monitor.registry import ApiSpec, discover
from bibliofabric_monitor.specs import REQUIRED_CREDENTIALS

try:
    import yaml
except ImportError:  # pragma: no cover - mkdocs env always has yaml
    yaml = None

DEFAULT_DATA_REPO = "utsmok/bibliofabric"
DEFAULT_DATA_REF = "monitor-data"

#: A compare entry with this reason is a defect-absent verdict, not an
#: inconclusive one; the report prints the two differently.
_REASON_DEFECT_ABSENT = "defect_reproduced_in_neither_run"

#: Consecutive runs with an inconclusive answer before a probe lands in
#: the needs-attention list.
STUCK_INCONCLUSIVE_RUNS = 4


@dataclass(frozen=True)
class Term:
    """One printable label with its glossary definition."""

    label: str
    definition: str


#: Labels for the bare upstream outcomes of the battery and the targeted
#: probes. The glossary renders these definitions verbatim.
OUTCOME_TERMS: dict[Any, Term] = {
    "reproduced": Term(
        "Reproduced",
        "The documented defect happened. For a quirk probe this is the"
        " expected result, not a client failure.",
    ),
    "not_reproduced": Term(
        "Not reproduced", "The documented defect did not happen in this run."
    ),
    "retired": Term(
        "API retired",
        "A control request answered HTTP 410, or every bare battery request"
        " did. The API is gone; migrate the probes to its replacement.",
    ),
    "honored": Term("Honored", "The API answered the request exactly as asked."),
    "conformant_status": Term(
        "Error status",
        "The API rejected the request with a 4xx status, for example 404 for"
        " a missing id.",
    ),
    "conformant_native": Term(
        "Native error body",
        "The answer is a 2xx whose body carries the protocol's own error, for"
        " example an OAI-PMH error code, an SRU diagnostic, or a GraphQL"
        " errors list.",
    ),
    "body_signalled": Term(
        "Error in body",
        "The answer is a 200 whose body reports an error in the provider's"
        " own format instead of an HTTP status.",
    ),
    "signalled_clamp": Term(
        "Clamp signalled",
        "The API cut the page size and said so in the answer, through an"
        " echoed page size or a next link.",
    ),
    "documented_status": Term(
        "Documented answer",
        "The probe answer carried the HTTP status that this API's spec"
        " records as stable known behavior, for example the 500 that"
        " lobidgnd answers for a missing id where other APIs answer 404. A"
        " different status shows up as an outcome change.",
    ),
    "silent": Term(
        "Wrong answer, no error",
        "The API answered with a result that differs from the request"
        " (fewer, extra, or other records, or missing values), and nothing"
        " in the answer says so.",
    ),
    "no_quota_signal": Term(
        "No quota headers", "The answer carried no quota headers. Descriptive only."
    ),
    "quota_signalled": Term(
        "Quota headers", "The answer carried quota headers. Descriptive only."
    ),
    "inconclusive": Term(
        "Inconclusive",
        "The transport could not answer (timeout, 429, 5xx after one retry),"
        " or the answer shape defeats the extractor. A comparison that"
        " involves such an answer cannot decide either. Says nothing about"
        " the contract and never counts as a change.",
    ),
    "not_applicable": Term(
        "n.a.",
        "There is no value to show: the probe does not apply to this API,"
        " did not run, or the client leg did not run.",
    ),
    "skipped": Term(
        "Skipped", "The probe did not run, or is missing from one of two runs."
    ),
    None: Term("n.a.", ""),
}

#: Labels for what the bibliofabric client did with the same answer.
CLIENT_OUTCOME_TERMS: dict[str, Term] = {
    "client_returned_correct": Term(
        "Correct answer", "The client returned the data the API sent."
    ),
    "client_guarded": Term(
        "Guarded",
        "The client raised a typed error before or instead of returning bad data.",
    ),
    "client_returned_silent": Term(
        "Passed on unchanged",
        "The client returned the API's wrong answer without raising an"
        " error, so the defect reaches the calling code.",
    ),
    "client_raised": Term(
        "Raised an error",
        "The client raised a typed error for an answer it could not use.",
    ),
    "client_error_untyped": Term(
        "Crashed",
        "The client raised an exception outside its typed error contract."
        " This is always a bibliofabric bug.",
    ),
    "client_na": Term("n.a.", ""),
}

#: Labels for the comparison verdicts between two runs.
VERDICT_TERMS: dict[str, Term] = {
    VERDICT_WORKAROUND_HARM: Term(
        "Workaround harmful",
        "The defect is gone but the client outcome got worse: the guard now"
        " hurts. A bibliofabric regression; the release gate fails.",
    ),
    VERDICT_MITIGATION_REGRESSION: Term(
        "Client regressed",
        "The defect persists and the client outcome got worse. A"
        " bibliofabric regression; the release gate fails.",
    ),
    VERDICT_NEW_CONTRACT_BREAK: Term(
        "New contract break",
        "The defect reproduces now and did not before. Upstream changed; the"
        " gate fails only when the client also got worse.",
    ),
    VERDICT_UPSTREAM_FIXED: Term(
        "Fixed upstream",
        "The defect no longer reproduces. Check whether the client-side"
        " workaround can go.",
    ),
    VERDICT_CONFIRMED_QUIRK: Term(
        "Quirk still present",
        "The documented defect reproduced in both runs. Normal for a"
        " documented quirk; the client is expected to guard it.",
    ),
    VERDICT_INTERMITTENT_FLIP: Term(
        "Flips between runs",
        "The probe is marked intermittent: the defect is expected to appear"
        " on some upstream answers and not others, so a switch between"
        " reproduced and absent is not a change. The API page reports how"
        " often the defect reproduced.",
    ),
    VERDICT_RETIRED: Term("API retired", ""),
    VERDICT_INCONCLUSIVE: Term("Inconclusive", ""),
    VERDICT_SKIPPED: Term("Skipped", ""),
    "defect_absent": Term(
        "Defect absent",
        "The defect did not happen in either run. The probe keeps watching:"
        " if the defect comes back, the next comparison reports a new"
        " contract break.",
    ),
}

OUTCOME_LABELS = {value: term.label for value, term in OUTCOME_TERMS.items()}
CLIENT_OUTCOME_LABELS = {
    value: term.label for value, term in CLIENT_OUTCOME_TERMS.items()
}
VERDICT_LABELS = {value: term.label for value, term in VERDICT_TERMS.items()}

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
    VERDICT_INTERMITTENT_FLIP,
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

#: How many recent runs the reproduced rate on an intermittent probe covers.
_REPRODUCED_WINDOW = 8

#: Likely causes for probes that stay inconclusive, from the package
#: README's "Classifier gaps" list. Keep the two lists in step.
_STUCK_CAUSES: dict[str, str] = {
    "arxiv.max-results-zero": (
        "answers a burst of server errors, so the retries end inconclusive"
    ),
    "dblp.unknown-param-ignored": "answers an anti-bot page instead of the API",
    "hkdir.dynamic-columns": (
        "answers 204 with no body, so the count has nothing to read"
    ),
}


def _label(value: Any) -> str:
    """The human label for an outcome enum value."""
    label = OUTCOME_LABELS.get(value) or CLIENT_OUTCOME_LABELS.get(value)
    if label:
        return label
    return str(value) if value else "n.a."


def _verdict_label(verdict: str | None) -> str:
    return VERDICT_LABELS.get(verdict or "", verdict or "n.a.")


def _verdict_entry_label(entry: Mapping[str, Any]) -> str:
    """The label for one compare entry, split by the inconclusive reason.

    compare.py reports one INCONCLUSIVE verdict for two situations: a run
    whose answer was inconclusive, and a defect that reproduced in neither
    run. The second is a definite observation, so it prints as its own
    label with its own glossary entry.
    """
    verdict = str(entry.get("verdict"))
    if verdict == VERDICT_INCONCLUSIVE and entry.get("reason") == _REASON_DEFECT_ABSENT:
        return VERDICT_TERMS["defect_absent"].label
    return _verdict_label(verdict)


def _glossary_page() -> str:
    """Render the glossary from the term tables."""
    sections = [
        (
            "Battery and targeted outcomes",
            "The battery sends six bare requests per API and reads the"
            " answer before the client library sees it. A targeted probe"
            " reports Reproduced or Not reproduced for one documented"
            " defect.",
            list(OUTCOME_TERMS.values()),
        ),
        (
            "Client outcomes",
            "What the bibliofabric client did with the same answer.",
            list(CLIENT_OUTCOME_TERMS.values()),
        ),
        (
            "Verdicts",
            "A verdict says how one targeted probe changed between this run"
            " and the previous one.",
            list(VERDICT_TERMS.values()),
        ),
    ]
    lines = [
        "# Glossary",
        "",
        "Every label the report prints, in one place. The JSON payloads on"
        " the data branch keep the underlying enum values.",
        "",
    ]
    seen: set[str] = set()
    for title, intro, terms in sections:
        lines += [f"## {title}", "", intro, ""]
        for term in terms:
            if term.label in seen or not term.definition:
                continue
            seen.add(term.label)
            lines += [f"### {term.label}", "", term.definition, ""]
    return "\n".join(lines)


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


def _data_url(repo: str, ref: str, path: str, *, render: bool) -> str:
    """A URL for a file on the monitor-data branch.

    ``render`` picks the GitHub page for Markdown files; ``raw`` serves
    the file itself for downloads.
    """
    verb = "blob" if render else "raw"
    return f"https://github.com/{repo}/{verb}/{ref}/{path}"


def _probe_evidence(
    run: RunData,
    probe_id: str,
    raw_pool: Path,
    data_repo: str,
    data_ref: str,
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
            f"[stored body]({_data_url(data_repo, data_ref, f'runs/raw/{stored}', render=False)})"
            if stored
            else "not stored (license)"
        )
        lines += [
            f"`{row['ref']}` (attempt {row.get('attempt')})",
            "",
            f"- {row.get('method')} `{row.get('url')}`",
            f"- status {row.get('status')}, {row.get('elapsed_ms')} ms,"
            f" {row.get('size')} bytes",
            f"- body: {body}",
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
        "Earlier runs for these probes (upstream behavior / client behavior):",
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


def _stuck_cause(
    row_by_probe: Mapping[tuple[str, str], dict[str, Any]],
    api: str,
    probe: str,
) -> str:
    """A plain-words cause for a stuck inconclusive probe, or "-"."""
    known = _STUCK_CAUSES.get(probe)
    if known:
        return known
    row = row_by_probe.get((api, probe)) or {}
    details = row.get("details") or {}
    if details.get("exception") == "TimeoutError":
        return "the probe times out"
    attempt = details.get("attempt_0") or {}
    status = details.get("status_code") or attempt.get("status")
    if status in (401, 403):
        return f"answers {status}, so the API key is missing or not accepted"
    if isinstance(status, int) and status >= HTTPStatus.INTERNAL_SERVER_ERROR:
        return f"answers server errors ({status})"
    if isinstance(status, int) and status >= HTTPStatus.BAD_REQUEST:
        return f"answers {status} to the probe request"
    if str(attempt.get("problem", "")).startswith("transport_error"):
        return "the connection fails"
    return "-"


def _stuck_inconclusive(
    run: RunData, history: list[RunData]
) -> list[tuple[str, list[tuple[str, int]]]]:
    """Targeted and battery probes inconclusive in the last runs in a row.

    Returns one (api, [(probe, streak), ...]) group per API, sorted; a
    probe's streak resets when a run misses it or answers definitely. Only
    streaks of STUCK_INCONCLUSIVE_RUNS or more appear.
    """
    window = history[-STUCK_INCONCLUSIVE_RUNS:]
    if len(window) < STUCK_INCONCLUSIVE_RUNS or window[-1] is not run:
        return []
    streaks: dict[tuple[str, str, str], int] = {}
    for past in reversed(window):
        seen: set[tuple[str, str, str]] = set()
        for row in past.results:
            key = (str(row.get("api")), str(row.get("kind")), str(row.get("probe")))
            seen.add(key)
            if row.get("raw_outcome") != "inconclusive":
                streaks[key] = 0
            elif key in streaks or past is run:
                streaks[key] = streaks.get(key, 0) + 1
        for key in streaks:
            if key not in seen:
                streaks[key] = 0
    grouped: dict[str, list[tuple[str, int]]] = {}
    for (api, _kind, probe), streak in sorted(streaks.items()):
        if streak >= STUCK_INCONCLUSIVE_RUNS:
            grouped.setdefault(api, []).append((probe, streak))
    return sorted(grouped.items())


def _findings(
    run: RunData,
    history: list[RunData],
    included_specs: Mapping[str, int],
    display_names: Mapping[str, str],
) -> list[str]:
    """The needs-attention lines, worst first."""
    findings: list[str] = [
        f"[{display_names.get(str(row.get('api')), row.get('api'))}]"
        f"(api/{row.get('api')}.md) crashed during the run; everything after"
        f" the crash is missing ({row.get('reason')})."
        for row in run.results
        if row.get("kind") == "api_crash"
    ]
    why = {
        VERDICT_WORKAROUND_HARM: (
            "the defect is gone upstream and the client outcome got worse,"
            " so the guard now hurts"
        ),
        VERDICT_MITIGATION_REGRESSION: (
            "the defect persists and the client outcome got worse"
        ),
        VERDICT_NEW_CONTRACT_BREAK: (
            "the defect reproduces now and did not before; the client may"
            " not guard it yet"
        ),
        VERDICT_UPSTREAM_FIXED: (
            "the defect no longer reproduces; check whether the client"
            " workaround can go"
        ),
    }
    for entry in run.compare.get("targeted", []):
        verdict = str(entry.get("verdict"))
        if verdict not in why:
            continue
        api = str(entry.get("api"))
        probe_id = str(entry.get("probe_id"))
        name = display_names.get(api, api)
        findings.append(
            f"{_verdict_label(verdict)} on"
            f" [{name} `{probe_id}`]({_probe_id_anchor(run, api, probe_id)}):"
            f" {why[verdict]}."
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
    excluded = run.meta.get("excluded") or []
    if isinstance(excluded, Mapping):
        for api, reason in sorted(excluded.items()):
            name = display_names.get(api, api)
            findings.append(f"{name} was skipped because {reason}.")
    elif excluded:
        findings.extend(f"Skipped: {entry}." for entry in excluded)
    # The stuck-probes table goes last so that it does not split the bullets.
    stuck = _stuck_inconclusive(run, history)
    if stuck:
        total = sum(len(probes) for _, probes in stuck)
        streak = max(s for _, probes in stuck for _, s in probes)
        api_word = "API" if len(stuck) == 1 else "APIs"
        probe_word = "probe" if total == 1 else "probes"
        verb = "has" if total == 1 else "have"
        row_by_probe = {
            (str(r.get("api")), str(r.get("probe"))): r for r in run.results
        }
        table = ["| API | Probes | Likely cause |", "|---|---|---|"]
        for api, probes in stuck:
            name = display_names.get(api, api)
            causes = {_stuck_cause(row_by_probe, api, probe) for probe, _ in probes}
            cause = " and ".join(sorted(c for c in causes if c != "-"))
            table.append(
                f"| [{name}](api/{api}.md) | {len(probes)} | {cause or 'Unknown'} |"
            )
        findings.append(
            f"- {total} {probe_word} on {len(stuck)} {api_word} {verb} been"
            f" inconclusive for the last {streak} runs in a row. Likely"
            " causes:\n\n" + "\n".join(table)
        )
    return findings


def _index_page(
    run: RunData,
    history: list[RunData],
    included_specs: Mapping[str, int],
    display_names: Mapping[str, str],
    data_repo: str,
    data_ref: str,
) -> str:
    meta = run.meta
    # The per-API table needs the width the page table of contents takes.
    lines = ["---", "hide:", "  - toc", "---", "", "# Contract monitor report", ""]
    started = str(meta["started_utc"])
    ended = meta.get("ended_utc")
    finished = f", finished {str(ended)[:16].replace('T', ' ')} UTC" if ended else ""
    lines += [
        f"Latest run `{run.run_id}`, started {started[:16].replace('T', ' ')}"
        f" UTC{finished}."
        "",
        f"bibliofabric {meta.get('bibliofabric_version')} at commit"
        f" {_commit_link(meta)}, monitor {meta.get('monitor_version')}."
        f" {len(run.requests)} requests against {len(included_specs)} APIs.",
        "",
    ]
    present = meta.get("credentials_present") or []
    if present:
        lines += [f"Credentials present: {', '.join(str(n) for n in present)}.", ""]

    findings = _findings(run, history, included_specs, display_names)
    lines += ["## Needs attention", ""]
    if findings:
        lines += [f"{len(findings)} finding{'' if len(findings) == 1 else 's'}:", ""]
        for finding in findings:
            # A finding with newlines is a block (the stuck-probes table)
            # and goes out verbatim; a one-line finding becomes a bullet.
            if "\n" in finding:
                lines += finding.splitlines()
            else:
                lines.append(f"- {finding}")
    else:
        lines += [
            "Nothing needs action in this run. Inconclusive cells in the"
            " table below are transport noise and never count as a change.",
        ]
    lines += [""]

    apis = sorted(
        {str(r.get("api")) for r in run.results} & set(included_specs),
    )
    lines += ["## Per-API results", ""]
    lines += [
        "Each column is one bare battery request and the answer the API"
        " gave; the last column counts the documented quirks that"
        " reproduced. **Wrong answer, no error** is the one bare outcome"
        " that hurts the client: the data is wrong and nothing in the"
        " answer says so. Labels: [glossary](glossary.md).",
        "",
    ]
    header = (
        ["API"]
        + [f"{PROBE_LABELS[probe]} ({probe})" for probe in PROBE_LABELS]
        + ["Quirks reproduced"]
    )
    lines += ["| " + " | ".join(header) + " |", "|---" * len(header) + "|"]
    for api in apis:
        name = display_names.get(api, api)
        battery = _battery_row_by_probe(run, api)
        cells = []
        for probe in PROBE_LABELS:
            row = battery.get(probe)
            if row is None:
                cells.append("n.a.")
                continue
            label = _label(row.get("raw_outcome"))
            if row.get("raw_outcome") == "silent":
                label = f"**{label}**"
            cells.append(label)
        targeted = [
            r
            for r in run.results
            if r.get("api") == api and r.get("kind") == "targeted"
        ]
        if targeted:
            reproduced = sum(
                1 for r in targeted if r.get("raw_outcome") == "reproduced"
            )
            quirks_cell = f"{reproduced} of {len(targeted)}"
        else:
            quirks_cell = "n.a."
        lines.append(
            f"| [{name}](api/{api}.md) | " + " | ".join(cells) + f" | {quirks_cell} |"
        )
    lines += [""]

    lines += _legend_section()
    lines += _verdict_counts_section(run)
    lines += _history_section(run, history, data_repo, data_ref)
    lines += _downloads_section(run, data_repo, data_ref)
    lines += [
        f"The monitor covers {len(included_specs)} APIs with"
        f" {sum(included_specs.values())} targeted probes; every covered"
        " API also runs the six-probe battery. The"
        " [glossary](glossary.md) defines every label, and"
        " [what the monitor does not check](open-coverage.md) lists the"
        " blind spots.",
        "",
    ]
    return "\n".join(lines)


def _legend_section() -> list[str]:
    return [
        "## The battery probes",
        "",
        "A good answer does what was asked or says what changed.",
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
    counts = Counter(
        _verdict_entry_label(entry) for entry in run.compare.get("targeted", [])
    )
    if not counts:
        return []
    lines = [
        "## Comparison versus the previous run",
        "",
        "| Verdict | Probes |",
        "|---|---|",
    ]
    order = {
        label: i
        for i, label in enumerate(
            [_verdict_label(v) for v in VERDICT_ORDER]
            + [VERDICT_TERMS["defect_absent"].label]
        )
    }
    lines.extend(
        f"| [{label}](glossary.md#{_github_slug(label)}) | {counts[label]} |"
        for label in sorted(counts, key=lambda item: order.get(item, 99))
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
            f"{len(battery_changes)} battery probes changed bare behavior"
            " between the two runs. The change is upstream behavior; the"
            " gate ignores it.",
        ]
    if recovered:
        lines += [
            f"{recovered} probes recovered from an earlier inconclusive"
            " run; recovery is not a change.",
        ]
    client_changes = run.compare.get("client_changed", [])
    if client_changes:
        worse = sum(1 for c in client_changes if c.get("worse"))
        lines += [
            f"The client outcome moved on {len(client_changes)} battery"
            f" probe{'' if len(client_changes) == 1 else 's'}, {worse} of them"
            " for the worse.",
        ]
    elif battery_changes or recovered:
        lines += ["No client outcome moved between the two runs."]
    lines += [""]
    return lines


def _history_section(
    run: RunData, history: list[RunData], data_repo: str, data_ref: str
) -> list[str]:
    lines = [
        "## Run history",
        "",
        "A run id links to that run's comparison with its predecessor.",
        "",
        "| When | Run | bibliofabric | Quirks reproduced | Verdicts versus previous |",
        "|---|---|---|---|---|",
    ]
    for past in reversed(history[-12:]):
        started = str(past.meta.get("started_utc"))
        verdict_counts = Counter(
            _verdict_entry_label(entry) for entry in past.compare.get("targeted", [])
        )
        verdict_summary = ", ".join(
            f"{label} {n}"
            for label, n in sorted(verdict_counts.items(), key=lambda item: -item[1])
        )
        reproduced = sum(
            1
            for r in past.results
            if r.get("kind") == "targeted" and r.get("raw_outcome") == "reproduced"
        )
        run_cell = f"`{past.run_id}`"
        if past.published and past.compare:
            run_cell = f"[`{past.run_id}`]({_data_url(data_repo, data_ref, f'runs/{past.run_id}/compare/compare.md', render=True)})"
        lines.append(
            f"| {started[:10]} {started[11:16]} | {run_cell} "
            f"| {past.meta.get('bibliofabric_version')} "
            f"| {reproduced} | {verdict_summary or 'first run'} |"
        )
    lines += [""]
    return lines


def _downloads_section(run: RunData, data_repo: str, data_ref: str) -> list[str]:
    lines = [
        "## Downloads",
        "",
    ]
    if not run.published:
        lines += [
            f"This report shows local run `{run.run_id}`, which is not on"
            " the data branch, so the record links are left out. A nightly"
            " run publishes its store to the data branch.",
            "",
        ]
        return lines
    branch_url = f"https://github.com/{data_repo}/tree/{data_ref}"
    lines += [
        f"This run's records live on the [monitor-data branch]({branch_url}):",
        "",
    ]
    for name in ("run.json", "results.jsonl", "requests.jsonl", "summary.json"):
        path = f"runs/{run.run_id}/{name}"
        lines.append(
            f"- [{name}]({_data_url(data_repo, data_ref, path, render=False)})"
        )
    if run.compare:
        lines.append(
            f"- [compare.json]({_data_url(data_repo, data_ref, f'runs/{run.run_id}/compare/compare.json', render=False)})"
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
            verdict_counts[_verdict_entry_label(entry)] += 1
    parts = [
        f"{n} {label.lower()}" if n > 1 else f"1 {label.lower()}"
        for label, n in sorted(verdict_counts.items(), key=lambda item: item[0].lower())
    ]
    battery = [
        r for r in run.results if r.get("api") == api and r.get("kind") == "battery"
    ]
    silent = sum(
        1
        for r in battery
        if r.get("raw_outcome") == "silent"
        or r.get("client_outcome") == "client_returned_silent"
    )
    battery_part = (
        f"The battery lost data silently on {silent} of {len(battery)} probes."
        if silent
        else "The battery lost no data silently."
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


def _reproduced_rate(history: list[RunData], api: str, probe_id: str) -> str:
    """How often an intermittent defect reproduced, over recent runs."""
    definite = [
        row
        for past in reversed(history)
        for row in past.results
        if (
            row.get("api") == api
            and row.get("probe") == probe_id
            and row.get("kind") == "targeted"
            and row.get("raw_outcome") in ("reproduced", "not_reproduced")
        )
    ][:_REPRODUCED_WINDOW]
    reproduced = sum(1 for row in definite if row.get("raw_outcome") == "reproduced")
    if len(definite) <= 1:
        return f"{reproduced} of {len(definite)} run"
    return f"{reproduced} of the last {len(definite)} runs"


def _api_page(
    run: RunData,
    api: str,
    docs_dir: Path,
    raw_pool: Path,
    history: list[RunData],
    data_repo: str,
    data_ref: str,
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
    if crash_rows:
        lines += [
            '!!! danger "The API crashed during this run"',
            "",
            f"Reason: `{crash_rows[0].get('reason')}`. Everything after the"
            " crash for this API is missing from the run.",
            "",
        ]
    quirks_page = (
        f"[upstream quirks](../../{api}/upstream-quirks.md) and the "
        if (docs_dir / api / "upstream-quirks.md").is_file()
        else ""
    )
    lines += [
        f"This API's contract is documented on the {quirks_page}"
        f"[client pages](../../{api}/index.md).",
        "",
    ]

    lines += ["## Battery results", ""]
    lines += [
        "Each row is one bare request and what the client made of the same"
        " answer. Labels: [glossary](../glossary.md).",
        "",
        "| Probe | Upstream behavior | Client behavior | As expected |",
        "|---|---|---|---|",
    ]
    notes: list[tuple[str, str]] = []
    for row in sorted(battery_rows, key=lambda r: str(r.get("probe"))):
        probe = str(row.get("probe"))
        matched = row.get("matched_expectations")
        expected = "Yes" if matched else ("No" if matched is not None else "n.a.")
        probe_name = f"{PROBE_LABELS.get(probe, probe)} ({probe})"
        upstream = _label(row.get("raw_outcome"))
        if row.get("raw_outcome") == "silent":
            upstream = f"**{upstream}**"
        lines.append(
            f"| {probe_name} | {upstream} | {_label(row.get('client_outcome'))}"
            f" | {expected} |"
        )
        if row.get("notes"):
            notes.append((probe_name, str(row["notes"])))
    lines += [""]
    if notes:
        lines += ["Notes:", ""]
        lines += [f"1. {probe_name}: {text}" for probe_name, text in notes]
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
        verdict_cell = _verdict_entry_label(verdict_entry) if verdict_entry else "n.a."
        if verdict_entry and str(verdict_entry.get("verdict")) in _PROBLEM_VERDICTS:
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
        if row.get("intermittent"):
            facts.append(("Reproduced in", _reproduced_rate(history, api, probe_id)))
        if quirk_link:
            facts.append(("Documented quirk", quirk_link))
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
        lines.append(_probe_evidence(run, probe_id, raw_pool, data_repo, data_ref))
    lines += _trend_table(api, targeted_rows, history)
    return "\n".join(lines)


def build_report(
    runs_dir: Path,
    out_dir: Path,
    *,
    data_repo: str = DEFAULT_DATA_REPO,
    data_ref: str = DEFAULT_DATA_REF,
) -> Path:
    """Write the Markdown report for the newest run into ``out_dir``.

    ``out_dir`` is the ``docs/monitor`` folder; quirk pages are found one
    level above it. ``data_ref`` pins the data-branch links; the docs
    deploy passes the fetched monitor-data commit. Returns the output
    directory.
    """
    history = load_runs(runs_dir)
    if not history:
        raise FileNotFoundError(f"no run directories with run.json under {runs_dir}")
    run = history[-1]
    docs_dir = out_dir.parent
    raw_pool = runs_dir / "raw"
    api_dir = out_dir / "api"
    api_dir.mkdir(parents=True, exist_ok=True)
    # The run had its credentials and the docs deploy has none; a missing
    # one here must not drop the API's page.
    every_credential = dict.fromkeys(
        chain.from_iterable(REQUIRED_CREDENTIALS.values()), "recorded"
    )
    specs = discover(credentials=every_credential)
    included_specs = {name: len(spec.targeted) for name, spec in specs.items()}
    display_names = _load_display_names(docs_dir)
    (out_dir / "index.md").write_text(
        _index_page(run, history, included_specs, display_names, data_repo, data_ref),
        encoding="utf-8",
    )
    (out_dir / "glossary.md").write_text(_glossary_page(), encoding="utf-8")
    apis = {str(r.get("api")) for r in run.results} & set(included_specs)
    for api in sorted(apis):
        (api_dir / f"{api}.md").write_text(
            _api_page(
                run,
                api,
                docs_dir,
                raw_pool,
                history,
                data_repo,
                data_ref,
                specs.get(api),
                display_names.get(api),
            ),
            encoding="utf-8",
        )
    return out_dir
