"""Workspace-level checks on the public exports of every package.

For each ``packages/*/src/*/__init__.py``: every public name (no leading
underscore) that the package ``__init__`` defines or imports for re-export
must be listed in ``__all__``, ``__all__`` must have no duplicates, and every
exported ``*Client`` class must have its sync twin exported too.

Module bindings such as ``import httpx`` or ``from . import models`` are not
counted: they are implementation imports, not part of the public API. The
sync twin of ``FooClient`` is ``FooSyncClient``; the core classes use the
``Sync`` prefix (``SyncBaseApiClient`` next to ``BaseApiClient``), so either
spelling satisfies the twin rule.
"""

from __future__ import annotations

import importlib
import types
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]


def _package_names() -> list[str]:
    return sorted(
        init.parent.name
        for init in (REPO_ROOT / "packages").glob("*/src/*/__init__.py")
    )


PACKAGE_NAMES = _package_names()


def _public_names(module: types.ModuleType, package: str) -> list[str]:
    """Public names bound in the module that are re-export candidates.

    Names are skipped when they are clearly not the package's own surface:
    module bindings (``import httpx``, ``from . import models``),
    ``__future__`` helpers, and values defined outside the package (for
    example the ``importlib.metadata`` exception used by the version probe).
    """
    names = []
    for name, value in vars(module).items():
        if name.startswith("_"):
            continue
        if isinstance(value, types.ModuleType):
            continue
        origin = getattr(value, "__module__", "")
        if origin and not origin.startswith(f"{package}."):
            continue
        if origin == "__future__":
            continue
        names.append(name)
    return names


@pytest.mark.parametrize("package", PACKAGE_NAMES)
def test_all_lists_every_public_export(package: str) -> None:
    module = importlib.import_module(package)
    declared = getattr(module, "__all__", None)
    assert declared is not None, f"{package}: __init__.py declares no __all__"

    duplicates = sorted({name for name in declared if declared.count(name) > 1})
    missing = sorted(set(_public_names(module, package)) - set(declared))
    problems: list[str] = []
    if duplicates:
        problems.append(f"duplicate __all__ entries: {duplicates}")
    if missing:
        problems.append(f"public names missing from __all__: {missing}")

    for name in declared:
        if not name.endswith("Client") or "Sync" in name:
            continue
        stem = name.removesuffix("Client")
        twins = {f"{stem}SyncClient", f"Sync{name}"}
        if not twins.intersection(declared):
            problems.append(
                f"{name} has no sync twin in __all__ (expected one of {sorted(twins)})"
            )

    assert not problems, f"{package}: " + "; ".join(problems)
