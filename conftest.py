"""Repository-wide pytest configuration.

The sync twins of the tests under ``packages/bibliofabric/tests/**/_sync/``
are not committed. This hook regenerates them before every collection, so
the sync copy of a test cannot drift from its ``_async/`` source.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent
GENERATOR = REPO_ROOT / "scripts" / "unasync.py"


def pytest_configure(config: pytest.Config) -> None:
    if hasattr(config, "workerinput"):
        return
    spec = importlib.util.spec_from_file_location("bibliofabric_unasync", GENERATOR)
    assert spec and spec.loader, f"cannot load {GENERATOR}"
    module = importlib.util.module_from_spec(spec)
    # ``@dataclass`` resolves string annotations through ``sys.modules``.
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    module.run(REPO_ROOT, tests_only=True)
