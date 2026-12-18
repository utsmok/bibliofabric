"""Tests for the fail-closed secret guard."""

import base64
import gzip
import json
from pathlib import Path
from urllib.parse import quote

from bibliofabric_monitor.guard import (
    collect_secret_values,
    scan_directory,
    scan_text,
)

ENV = {
    "OPENALEX_API_KEY": "sup3rsecret-key-value",
    "DBLP_COOKIE": "cookie-value-123456",
    "MONITOR_MAILTO": "monitor@example.org",
}


def _write_run(run_dir: Path) -> None:
    """Create a minimal run directory: jsonl files plus one gz body."""
    (run_dir / "raw").mkdir(parents=True)
    body = json.dumps({"results": ["one", "two"]}).encode("utf-8")
    (run_dir / "raw" / "abc123.gz").write_bytes(gzip.compress(body))
    (run_dir / "requests.jsonl").write_text(
        json.dumps(
            {
                "api": "openalex",
                "ref": "openalex.sample.raw",
                "url": "https://api.openalex.org/works",
                "params": {"per_page": "1"},
            }
        )
        + "\n",
        encoding="utf-8",
    )
    (run_dir / "results.jsonl").write_text(
        json.dumps(
            {
                "api": "openalex",
                "kind": "targeted",
                "probe": "openalex.sample",
                "details": {"attempt_0": {"note": "all clean here"}},
            }
        )
        + "\n",
        encoding="utf-8",
    )


def test_clean_run_has_no_hits(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    _write_run(run_dir)
    assert scan_directory(run_dir, ENV) == []


def test_secret_in_requests_jsonl_is_found(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    _write_run(run_dir)
    path = run_dir / "requests.jsonl"
    rows = path.read_text(encoding="utf-8").replace(
        '"per_page": "1"', '"api_key": "sup3rsecret-key-value"'
    )
    path.write_text(rows, encoding="utf-8")
    hits = scan_directory(run_dir, ENV)
    assert [hit.name for hit in hits] == ["OPENALEX_API_KEY"]
    assert str(hits[0].path) == "requests.jsonl"
    assert "sup3rsecret" not in hits[0].describe()


def test_secret_inside_gz_body_is_found(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    _write_run(run_dir)
    body = json.dumps({"error": "bad cookie-value-123456 token"}).encode("utf-8")
    (run_dir / "raw" / "abc123.gz").write_bytes(gzip.compress(body))
    hits = scan_directory(run_dir, ENV)
    assert [(hit.name, hit.path) for hit in hits] == [("DBLP_COOKIE", "raw/abc123.gz")]


def test_secret_in_details_dict_is_found(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    _write_run(run_dir)
    path = run_dir / "results.jsonl"
    rows = path.read_text(encoding="utf-8").replace(
        "all clean here", "probe failed with sup3rsecret-key-value attached"
    )
    path.write_text(rows, encoding="utf-8")
    hits = scan_directory(run_dir, ENV)
    assert [hit.name for hit in hits] == ["OPENALEX_API_KEY"]


def test_url_encoded_and_base64_variants_are_found(tmp_path: Path) -> None:
    run_dir = tmp_path / "run"
    _write_run(run_dir)
    encoded = quote("sup3rsecret-key-value", safe="")
    (run_dir / "log.txt").write_text(
        f"redirect: ?api_key={encoded}\n", encoding="utf-8"
    )
    b64 = base64.b64encode(b"sup3rsecret-key-value").decode("ascii")
    (run_dir / "b64.txt").write_text(f"token: {b64}\n", encoding="utf-8")
    names = {hit.name for hit in scan_directory(run_dir, ENV)}
    assert names == {"OPENALEX_API_KEY"}


def test_mailto_values_are_scanned_like_secrets(tmp_path) -> None:
    """Contact addresses are scanned; only the User-Agent may carry them."""
    collected = collect_secret_values(ENV)
    assert sorted(collected) == ["DBLP_COOKIE", "MONITOR_MAILTO", "OPENALEX_API_KEY"]
    row = json.dumps(
        {
            "api": "x",
            "request_headers": {"User-Agent": "monitor (mailto:monitor@example.org)"},
        },
    )
    (tmp_path / "requests.jsonl").write_text(row, encoding="utf-8")
    (tmp_path / "details.txt").write_text(
        "note mailed to monitor@example.org", encoding="utf-8"
    )
    hits = scan_directory(tmp_path, ENV)
    assert [(hit.name, hit.path) for hit in hits] == [("MONITOR_MAILTO", "details.txt")]


def test_scan_text_finds_url_encoded_value() -> None:
    encoded = quote("cookie-value-123456", safe="")
    hits = scan_text(f"see https://host/auth?token={encoded} end", ENV)
    assert [hit.name for hit in hits] == ["DBLP_COOKIE"]


def test_short_values_are_ignored() -> None:
    assert collect_secret_values({"X_API_KEY": "abc"}) == {}
