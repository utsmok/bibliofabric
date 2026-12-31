"""Tests for env-var credential loading, row redaction, and exclusions."""

import json
import os
from pathlib import Path

from pytest import MonkeyPatch

from bibliofabric_monitor.registry import excluded_apis
from bibliofabric_monitor.runner import _redact_row
from bibliofabric_monitor.transport import load_credentials


def test_load_credentials_merges_env_over_file(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    monkeypatch.setattr(os, "environ", {"OPENALEX_API_KEY": "from-env"})
    env_file = tmp_path / ".env"
    env_file.write_text("OPENALEX_API_KEY=from-file\n", encoding="utf-8")
    credentials = load_credentials(env_file)
    assert credentials == {"OPENALEX_API_KEY": "from-env"}


def test_load_credentials_fills_names_missing_from_file(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    monkeypatch.setattr(
        os,
        "environ",
        {
            "DBLP_COOKIE": "cookie-value",
            "DOAB_APIKEY": "doab-value",
            "CROSSREF_PLUS_TOKEN": "plus-value",
            "OPENAIRE_TOKEN_URL": "https://example.org/token",
            "PATH": "/usr/bin",
        },
    )
    env_file = tmp_path / ".env"
    env_file.write_text("OPENALEX_API_KEY=from-file\n", encoding="utf-8")
    credentials = load_credentials(env_file)
    assert credentials == {
        "OPENALEX_API_KEY": "from-file",
        "DBLP_COOKIE": "cookie-value",
        "DOAB_APIKEY": "doab-value",
        "CROSSREF_PLUS_TOKEN": "plus-value",
    }


def test_load_credentials_missing_file_returns_env_only(
    tmp_path: Path, monkeypatch: MonkeyPatch
) -> None:
    monkeypatch.setattr(os, "environ", {"PUBMED_API_KEY": "pm-value"})
    credentials = load_credentials(tmp_path / "absent.env")
    assert credentials == {"PUBMED_API_KEY": "pm-value"}


def test_redact_row_scrubs_details_notes_and_client_note() -> None:
    row = {
        "api": "openalex",
        "kind": "targeted",
        "probe": "openalex.sample",
        "details": {
            "attempt_0": {"error": "request to ?api_key=plain-secret-value failed"},
            "nested": ["see https://host/x?token=plain-secret-value", 42],
        },
        "notes": "replayed with api_key=plain-secret-value and it worked",
        "client_note": "Authorization: Bearer plain-secret-value",
        "reason": None,
        "status_code": 200,
    }
    redacted = _redact_row(row)
    text = json.dumps(redacted)
    assert "plain-secret-value" not in text
    assert redacted["details"]["nested"][1] == 42
    assert redacted["status_code"] == 200


def test_excluded_apis_names_missing_credentials() -> None:
    with_all = excluded_apis(
        {
            "BASE_API_KEY": "x",
            "CORE_API_KEY": "y",
            "NASADS_API_TOKEN": "z",
            "OPENPOLICYFINDER_API_KEY": "w",
            "WANFANG_API_KEY": "v",
        }
    )
    assert with_all == {}
    without = excluded_apis({})
    assert set(without) == {"base", "core", "nasads", "openpolicyfinder", "wanfang"}
    assert "BASE_API_KEY" in without["base"]
    assert "WANFANG_API_KEY" in without["wanfang"]
