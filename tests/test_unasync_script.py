"""Tests for scripts/unasync.py.

Each test copies a real workspace package into ``tmp_path`` and runs the
script's functions (or the script itself) against the copy, never against
this repository in write mode.
"""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "unasync.py"
PACKAGE = "diurnalia"


def _script_module():
    spec = importlib.util.spec_from_file_location("bibliofabric_unasync", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _copy_package(tmp_path: Path) -> Path:
    """Copy one workspace package into a fake repository root."""
    root = tmp_path / "repo"
    (root / "packages").mkdir(parents=True)
    shutil.copytree(
        REPO_ROOT / "packages" / PACKAGE,
        root / "packages" / PACKAGE,
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    return root


def _run_script(
    root: Path, *args: str, cwd: Path | None = None
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root), *args],
        capture_output=True,
        text=True,
        cwd=cwd or tmp_cwd(),
        check=False,
    )


def tmp_cwd() -> Path:
    return Path("/tmp")


def test_write_mode_removes_orphaned_sync_files(tmp_path: Path) -> None:
    root = _copy_package(tmp_path)
    pkg = root / "packages" / PACKAGE
    orphan_src = pkg / "src" / "diurnalia" / "_sync" / "stale_module.py"
    orphan_src.write_text("# orphan\n", encoding="utf-8")
    orphan_test = pkg / "tests" / "_sync" / "test_stale.py"
    orphan_test.write_text("# orphan\n", encoding="utf-8")
    kept = pkg / "src" / "diurnalia" / "_sync" / "client.py"

    unasync = _script_module()
    assert unasync.run(root, packages=[PACKAGE]) == 0

    assert not orphan_src.exists()
    assert not orphan_test.exists()
    assert kept.exists()


def test_check_reports_orphans_and_file_count(tmp_path: Path) -> None:
    root = _copy_package(tmp_path)
    orphan = (
        root / "packages" / PACKAGE / "src" / "diurnalia" / "_sync" / "stale_module.py"
    )
    orphan.write_text("# orphan\n", encoding="utf-8")

    result = _run_script(root, "--check", "--package", PACKAGE)

    assert result.returncode == 1
    assert (
        f"orphan: packages/{PACKAGE}/src/diurnalia/_sync/stale_module.py"
        in result.stdout
    )
    assert "checked 0 sync files" not in result.stdout
    assert "checked " in result.stdout and "sync files" in result.stdout
    digits = result.stdout.split("checked ", 1)[1].split(" sync files", 1)[0]
    assert digits.isdigit()


def test_only_the_async_path_component_is_renamed(tmp_path: Path) -> None:
    root = _copy_package(tmp_path)
    helper = root / "packages" / PACKAGE / "tests" / "_async" / "test_async_helpers.py"
    helper.write_text("def test_helper() -> None:\n    assert True\n", encoding="utf-8")

    unasync = _script_module()
    assert unasync.run(root, packages=[PACKAGE]) == 0

    twin = root / "packages" / PACKAGE / "tests" / "_sync" / "test_async_helpers.py"
    renamed = root / "packages" / PACKAGE / "tests" / "_sync" / "test_sync_helpers.py"
    assert twin.exists()
    assert not renamed.exists()
    assert "def test_helper" in twin.read_text(encoding="utf-8")


def test_extra_replacements_override_class_renames(tmp_path: Path) -> None:
    root = _copy_package(tmp_path)
    pyproject = root / "packages" / PACKAGE / "pyproject.toml"
    data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    assert "unasync" not in data.get("tool", {})
    pyproject.write_text(
        pyproject.read_text(encoding="utf-8")
        + '\n[tool.unasync]\nreplacements = { DiurnaliaClient = "DiurnaliaLegacyClient" }\n',
        encoding="utf-8",
    )

    unasync = _script_module()
    assert unasync.run(root, packages=[PACKAGE]) == 0

    client = (
        root / "packages" / PACKAGE / "src" / "diurnalia" / "_sync" / "client.py"
    ).read_text(encoding="utf-8")
    assert "class DiurnaliaLegacyClient" in client
    assert "class DiurnaliaSyncClient" not in client


def test_asyncio_import_in_async_source_is_rejected(tmp_path: Path) -> None:
    root = _copy_package(tmp_path)
    source = root / "packages" / PACKAGE / "src" / "diurnalia" / "_async" / "client.py"
    source.write_text(
        source.read_text(encoding="utf-8") + "\n\nimport asyncio\n",
        encoding="utf-8",
    )

    unasync = _script_module()
    with pytest.raises(SystemExit, match="must not import asyncio"):
        unasync.run(root, packages=[PACKAGE])


def test_runs_from_another_working_directory(tmp_path: Path) -> None:
    root = _copy_package(tmp_path)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()

    result = _run_script(root, "--package", PACKAGE, cwd=elsewhere)
    assert result.returncode == 0, result.stderr
    twin = root / "packages" / PACKAGE / "src" / "diurnalia" / "_sync" / "client.py"
    assert "class DiurnaliaSyncClient" in twin.read_text(encoding="utf-8")

    result = _run_script(root, "--check", "--package", PACKAGE, cwd=elsewhere)
    assert result.returncode == 0, result.stderr
    assert "checked " in result.stdout
