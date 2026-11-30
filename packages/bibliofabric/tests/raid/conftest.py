"""Shared fixtures used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

import json
from pathlib import Path
from typing import Any

import pytest

from bibliofabric.raid import RaidSettings

FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict | list:
    """Load a trimmed real-API payload from ``tests/fixtures``."""
    return json.loads((FIXTURES / name).read_text())


def load_object(name: str) -> dict[str, Any]:
    """Load a fixture that is a JSON object, for keyed access in tests."""
    fixture = load_fixture(name)
    assert isinstance(fixture, dict)
    return fixture


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries.

    Every optional field is explicit, so the suite ignores ``RAID_``
    variables exported in the shell.
    """
    return RaidSettings(
        _env_file=None,
        timeout=5.0,
        connect_timeout=None,
        follow_redirects=False,
        max_retries=0,
        max_retry_wait=0.05,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        rate_limits={},
        user_agent=None,
        mailto=None,
    )
