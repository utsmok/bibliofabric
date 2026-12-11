"""Tests for scripts/unasync.py.

Each test builds a small fake repository under ``tmp_path`` with the real
layout (``packages/bibliofabric/src/bibliofabric/<client>/`` and
``packages/bibliofabric/tests/<client>/``) and runs the script's functions or
the script itself against it, never against this repository in write mode.
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "unasync.py"

ALPHA_ASYNC_CLIENT = '''"""Alpha client; the single source of truth for the sync twin."""

from ..models import Holder


class Shared:
    """A class the beta client also names, for a different thing."""


class AlphaClient(Holder):
    """Entry point."""

    async def fetch(self):
        return Shared()
'''

BETA_ASYNC_CLIENT = '''"""Beta client; imports a class with the same name as alpha's."""

from ..models import Shared


class BetaClient(Shared):
    """Entry point."""

    async def fetch(self):
        return Shared()


class BetaPager:
    """Helper class."""
'''

CORE_ASYNC_BASE = '''"""Core base client."""

from .config import Settings


class BaseApiClient(Settings):
    """Core entry point."""

    async def fetch(self):
        return None


class SampleClient(Settings):
    """Core resource."""
'''


def _script_module():
    spec = importlib.util.spec_from_file_location("bibliofabric_unasync", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    # ``@dataclass`` resolves string annotations through ``sys.modules``.
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _fake_repo(tmp_path: Path) -> Path:
    """Build a fake repository with the core and two client units."""
    root = tmp_path / "repo"
    src = root / "packages" / "bibliofabric" / "src" / "bibliofabric"
    tests = root / "packages" / "bibliofabric" / "tests"
    _write(src / "__init__.py", "")
    _write(src / "config.py", "class Settings:\n    pass\n")
    _write(src / "_async" / "__init__.py", "")
    _write(src / "_async" / "base.py", CORE_ASYNC_BASE)
    for client in ("alpha", "beta"):
        _write(src / client / "__init__.py", "")
        _write(
            src / client / "models.py",
            "class Holder:\n    pass\n\n\nclass Shared:\n    pass\n",
        )
        _write(src / client / "_async" / "__init__.py", "")
    _write(src / "alpha" / "_async" / "client.py", ALPHA_ASYNC_CLIENT)
    _write(src / "beta" / "_async" / "client.py", BETA_ASYNC_CLIENT)
    _write(tests / "__init__.py", "")
    _write(tests / "_async" / "__init__.py", "")
    _write(
        tests / "_async" / "test_core.py",
        "from bibliofabric import BaseApiClient\n\n\nasync def test_core():\n    assert BaseApiClient\n",
    )
    _write(tests / "alpha" / "__init__.py", "")
    _write(tests / "alpha" / "_async" / "__init__.py", "")
    _write(
        tests / "alpha" / "_async" / "test_client.py",
        "from bibliofabric.alpha import AlphaClient, Shared\n\n\nasync def test_alpha():\n    assert AlphaClient and Shared\n",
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


def _generated(root: Path) -> dict[str, str]:
    """Return every generated twin below the fake package, keyed by relative path."""
    package = root / "packages" / "bibliofabric"
    return {
        path.relative_to(root).as_posix(): path.read_text(encoding="utf-8")
        for path in package.rglob("*.py")
        if "_sync" in path.parts
    }


def test_class_renames_stay_inside_their_unit(tmp_path: Path) -> None:
    root = _fake_repo(tmp_path)

    unasync = _script_module()
    assert unasync.run(root) == 0

    twins = _generated(root)
    src = "packages/bibliofabric/src/bibliofabric"
    # The core twins use the suffix rule and do not swallow the clients.
    core = twins[f"{src}/_sync/base.py"]
    assert "class BaseApiSyncClient(Settings):" in core
    assert "class SampleSyncClient(Settings):" in core
    # alpha defines ``Shared`` in an ``_async`` source, so its twin renames it.
    alpha = twins[f"{src}/alpha/_sync/client.py"]
    assert "class AlphaSyncClient(Holder):" in alpha
    assert "return SyncShared()" in alpha
    # beta's ``Shared`` comes from a plain module: the token must not be renamed.
    beta = twins[f"{src}/beta/_sync/client.py"]
    assert "class BetaSyncClient(Shared):" in beta
    assert "from ..models import Shared" in beta
    assert "SyncShared" not in beta
    assert "class SyncBetaPager:" in beta
    # A client unit does not see the core's class renames beyond the base classes.
    assert "SyncAlphaClient" not in alpha
    # Test twins follow their client's renames.
    alpha_test = twins["packages/bibliofabric/tests/alpha/_sync/test_client.py"]
    assert "from bibliofabric.alpha import AlphaSyncClient, SyncShared" in alpha_test
    assert "AlphaSyncClient and SyncShared" in alpha_test
    # Exactly the expected twins exist.
    assert sorted(twins) == sorted(
        [
            "packages/bibliofabric/tests/_sync/__init__.py",
            "packages/bibliofabric/tests/_sync/test_core.py",
            "packages/bibliofabric/tests/alpha/_sync/__init__.py",
            "packages/bibliofabric/tests/alpha/_sync/test_client.py",
            f"{src}/_sync/__init__.py",
            f"{src}/_sync/base.py",
            f"{src}/alpha/_sync/__init__.py",
            f"{src}/alpha/_sync/client.py",
            f"{src}/beta/_sync/__init__.py",
            f"{src}/beta/_sync/client.py",
        ]
    )


def test_write_mode_removes_orphaned_sync_files(tmp_path: Path) -> None:
    root = _fake_repo(tmp_path)
    src = root / "packages" / "bibliofabric" / "src" / "bibliofabric"
    orphans = [
        src / "_sync" / "stale_core.py",
        src / "alpha" / "_sync" / "stale_module.py",
        root
        / "packages"
        / "bibliofabric"
        / "tests"
        / "alpha"
        / "_sync"
        / "test_stale.py",
    ]
    for orphan in orphans:
        _write(orphan, "# orphan\n")
    kept = src / "alpha" / "_sync" / "client.py"

    unasync = _script_module()
    assert unasync.run(root) == 0

    assert not any(orphan.exists() for orphan in orphans)
    assert kept.exists()


def test_tests_only_leaves_source_twins_alone(tmp_path: Path) -> None:
    root = _fake_repo(tmp_path)
    assert _script_module().run(root) == 0
    src = root / "packages/bibliofabric/src/bibliofabric"
    edited = src / "beta/_sync/client.py"
    edited.write_text(
        edited.read_text(encoding="utf-8") + "# edited by hand\n", encoding="utf-8"
    )
    orphan = src / "beta/_sync/stale_module.py"
    _write(orphan, "# orphan\n")
    removed_twin = root / "packages/bibliofabric/tests/alpha/_sync/test_client.py"
    removed_twin.unlink()

    result = _run_script(root, "--tests-only")

    assert result.returncode == 0, result.stderr
    assert "generated 1 sync files and removed 0 orphaned files" in result.stdout
    assert "AlphaSyncClient" in removed_twin.read_text(encoding="utf-8")
    # The committed source twins are not a test run's business.
    assert edited.read_text(encoding="utf-8").endswith("# edited by hand\n")
    assert orphan.exists()

    again = _run_script(root, "--tests-only")

    assert "generated 0 sync files and removed 0 orphaned files" in again.stdout


def test_check_reports_orphans_and_file_count(tmp_path: Path) -> None:
    root = _fake_repo(tmp_path)
    orphan = (
        root
        / "packages"
        / "bibliofabric"
        / "src"
        / "bibliofabric"
        / "alpha"
        / "_sync"
        / "stale_module.py"
    )
    _write(orphan, "# orphan\n")
    # Test twins are generated before every pytest run and not committed, so
    # a stale one and an orphaned one are not the check's business.
    tests = root / "packages/bibliofabric/tests"
    _write(tests / "_sync/test_core.py", "# stale\n")
    _write(tests / "alpha/_sync/test_stale.py", "# orphan\n")

    result = _run_script(root, "--check")

    assert result.returncode == 1
    assert (
        "orphan: packages/bibliofabric/src/bibliofabric/alpha/_sync/stale_module.py"
        in result.stdout
    )
    assert "packages/bibliofabric/tests" not in result.stdout
    assert "checked 6 sync files for 3 units" in result.stdout


def test_check_reports_a_stale_twin(tmp_path: Path) -> None:
    root = _fake_repo(tmp_path)
    assert _script_module().run(root) == 0
    twin = (
        root
        / "packages"
        / "bibliofabric"
        / "src"
        / "bibliofabric"
        / "beta"
        / "_sync"
        / "client.py"
    )
    twin.write_text(
        twin.read_text(encoding="utf-8") + "\n# edited by hand\n", encoding="utf-8"
    )

    result = _run_script(root, "--check")

    assert result.returncode == 1
    assert "stale: " in result.stdout and "beta/_sync/client.py" in result.stdout


def test_only_the_async_path_component_is_renamed(tmp_path: Path) -> None:
    root = _fake_repo(tmp_path)
    helper = (
        root
        / "packages"
        / "bibliofabric"
        / "tests"
        / "alpha"
        / "_async"
        / "test_async_helpers.py"
    )
    _write(helper, "def test_helper() -> None:\n    assert True\n")

    unasync = _script_module()
    assert unasync.run(root) == 0

    twin_dir = root / "packages" / "bibliofabric" / "tests" / "alpha" / "_sync"
    twin = twin_dir / "test_async_helpers.py"
    renamed = twin_dir / "test_sync_helpers.py"
    assert twin.exists()
    assert not renamed.exists()
    assert "def test_helper" in twin.read_text(encoding="utf-8")


def test_asyncio_import_in_async_source_is_rejected(tmp_path: Path) -> None:
    root = _fake_repo(tmp_path)
    source = (
        root
        / "packages"
        / "bibliofabric"
        / "src"
        / "bibliofabric"
        / "alpha"
        / "_async"
        / "client.py"
    )
    source.write_text(
        source.read_text(encoding="utf-8") + "\n\nimport asyncio\n",
        encoding="utf-8",
    )

    unasync = _script_module()
    with pytest.raises(SystemExit, match="must not import asyncio"):
        unasync.run(root)


def test_runs_from_another_working_directory(tmp_path: Path) -> None:
    root = _fake_repo(tmp_path)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()

    result = _run_script(root, cwd=elsewhere)
    assert result.returncode == 0, result.stderr
    twin = (
        root
        / "packages"
        / "bibliofabric"
        / "src"
        / "bibliofabric"
        / "alpha"
        / "_sync"
        / "client.py"
    )
    assert "class AlphaSyncClient(Holder):" in twin.read_text(encoding="utf-8")

    result = _run_script(root, "--check", cwd=elsewhere)
    assert result.returncode == 0, result.stderr
    assert "checked 6 sync files for 3 units" in result.stdout


TWO_EMIT_LOOPS_SOURCE = '''"""Two loops over ``self._emit``; only the yielding one collapses."""


async def kept_lines(self):
    kept = []
    async for entity in self._emit(self._page()):
        kept.append(entity)
    return kept


async def streamed_lines(self):
    async for item in self._emit(
        self._stream(),
        10,
    ):
        yield item
'''


def test_emit_collapse_is_exact_across_two_loops(tmp_path: Path) -> None:
    """A loop without a ``yield`` body must survive a later loop that yields."""
    root = _fake_repo(tmp_path)
    source = (
        root
        / "packages"
        / "bibliofabric"
        / "src"
        / "bibliofabric"
        / "alpha"
        / "_async"
        / "streams.py"
    )
    _write(source, TWO_EMIT_LOOPS_SOURCE)

    unasync = _script_module()
    assert unasync.run(root) == 0

    twin = (
        root
        / "packages"
        / "bibliofabric"
        / "src"
        / "bibliofabric"
        / "alpha"
        / "_sync"
        / "streams.py"
    ).read_text(encoding="utf-8")
    # The first loop has no ``yield`` body: it stays a plain loop, verbatim,
    # and must not swallow the second loop.
    assert (
        "for entity in self._emit(self._page()):\n        kept.append(entity)\n" in twin
    )
    assert "yield from self._emit(self._page())" not in twin
    assert "kept.append(entity)" in twin
    assert "yield entity" not in twin
    # The second loop yields: it collapses, including a multi-line call,
    # whose original shape ruff format keeps.
    assert "yield from self._emit(\n        self._stream(),\n        10,\n    )" in twin
    assert "def streamed_lines(self):" in twin
