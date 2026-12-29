"""Repository-wide pytest configuration.

The sync twins of the tests under ``packages/bibliofabric/tests/**/_sync/``
are not committed. This hook regenerates them before every collection, so
the sync copy of a test cannot drift from its ``_async/`` source.

A session fixture refuses DNS resolution of every host but loopback, so a
request that escapes pytest-httpx fails with a clear error instead of
reaching a live API.
"""

from __future__ import annotations

import importlib.util
import socket
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from unittest import mock

import pytest

REPO_ROOT = Path(__file__).resolve().parent
GENERATOR = REPO_ROOT / "scripts" / "unasync.py"

_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1", None})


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


@pytest.fixture(scope="session", autouse=True)
def _no_network() -> Iterator[None]:
    """Refuse DNS resolution of any host but loopback for the whole session.
    pytest-httpx answers every request a test makes. A request that escapes
    it would otherwise reach a live API from a unit test.
    """
    resolve = socket.getaddrinfo

    def guarded(host: Any, *args: Any, **kwargs: Any) -> list[tuple[Any, ...]]:
        if host in _LOOPBACK_HOSTS:
            return resolve(host, *args, **kwargs)
        raise OSError(f"network access is disabled in tests: tried to resolve {host!r}")

    with mock.patch.object(socket, "getaddrinfo", guarded):
        yield
