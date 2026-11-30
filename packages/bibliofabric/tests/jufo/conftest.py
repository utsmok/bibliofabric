"""Shared fixtures and payload builders used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

import json
from pathlib import Path

import pytest

from bibliofabric.jufo import JufoSettings

BASE_URL = "https://jufo-rest.csc.fi/v1.1"
FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict | list:
    """Load a trimmed real-API payload from ``tests/fixtures``."""
    return json.loads((FIXTURES / name).read_text())


def channel() -> dict:
    """A trimmed real journal record (JUFO id 64592)."""
    record = load_fixture("channel_journal.json")
    assert isinstance(record, dict)
    return record


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries."""
    return JufoSettings(
        _env_file=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=2,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )
