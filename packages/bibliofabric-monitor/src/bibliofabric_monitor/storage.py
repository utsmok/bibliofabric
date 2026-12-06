"""Writers for a run directory: run.json, requests.jsonl, results.jsonl, summary.json."""

import json
import platform
import socket
import subprocess
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

import bibliofabric_monitor

MONITOR_VERSION = bibliofabric_monitor.__version__


def _package_version(name: str) -> str:
    try:
        return version(name)
    except PackageNotFoundError:
        return "unknown"


def git_sha(worktree: Path) -> str:
    """Return the HEAD commit of the worktree, or 'unknown'."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=worktree,
            capture_output=True,
            text=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return "unknown"
    return result.stdout.strip()


def new_run_metadata(
    *,
    run_id: str,
    suite: str,
    apis_requested: list[str],
    included: list[str],
    excluded: dict[str, str],
    credentials_present: list[str],
    concurrency: int,
    worktree: Path,
) -> dict[str, Any]:
    """Assemble the run.json payload; call once at run start, then set ended_utc."""
    return {
        "run_id": run_id,
        "suite": suite,
        "apis_requested": apis_requested,
        "concurrency": concurrency,
        "started_utc": _now_utc(),
        "ended_utc": None,
        "host": socket.gethostname(),
        "monitor_version": MONITOR_VERSION,
        "bibliofabric_version": _package_version("bibliofabric"),
        "bibliofabric_git_sha": git_sha(worktree),
        "python_version": platform.python_version(),
        "credentials_present": sorted(credentials_present),
        "included": included,
        "excluded": excluded,
    }


class RunStore:
    """Append-only writer for one run directory."""

    def __init__(self, out_dir: Path) -> None:
        self.out_dir = out_dir
        self.raw_dir = out_dir / "raw"
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.raw_dir.mkdir(parents=True, exist_ok=True)

    def write_run_metadata(self, meta: dict[str, Any]) -> None:
        """Write run.json."""
        self._write_json("run.json", meta)

    def finish_run(self, meta: dict[str, Any]) -> None:
        """Stamp ended_utc and rewrite run.json."""
        meta["ended_utc"] = _now_utc()
        self.write_run_metadata(meta)

    def append_request(self, row: dict[str, Any]) -> None:
        """Append one row to requests.jsonl."""
        self._append_jsonl("requests.jsonl", row)

    def append_result(self, row: dict[str, Any]) -> None:
        """Append one row to results.jsonl."""
        self._append_jsonl("results.jsonl", row)

    def read_results(self) -> list[dict[str, Any]]:
        """Read every result row back, for compare."""
        path = self.out_dir / "results.jsonl"
        if not path.is_file():
            return []
        return [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").splitlines()
            if line
        ]

    def write_summary(self, summary: dict[str, Any]) -> None:
        """Write summary.json."""
        self._write_json("summary.json", summary)

    def write_compare(
        self, compare_json: dict[str, Any], markdown: str, out_dir: Path | None
    ) -> None:
        """Write compare.json and compare.md."""
        target = out_dir if out_dir is not None else self.out_dir
        target.mkdir(parents=True, exist_ok=True)
        (target / "compare.json").write_text(
            json.dumps(compare_json, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        (target / "compare.md").write_text(markdown, encoding="utf-8")

    def _write_json(self, name: str, payload: dict[str, Any]) -> None:
        (self.out_dir / name).write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

    def _append_jsonl(self, name: str, row: dict[str, Any]) -> None:
        with (self.out_dir / name).open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def _now_utc() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")
