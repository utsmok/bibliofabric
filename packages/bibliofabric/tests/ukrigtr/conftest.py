"""Shared fixtures and payload builders used by both test variants."""

import json
from pathlib import Path

import pytest

from bibliofabric.ukrigtr import UkriGtrSettings

V3_BASE_URL = "https://gtr.ukri.org/api/v3"


def load_fixture(name: str) -> dict:
    """Load a trimmed real-API payload from ``tests/fixtures``."""
    path = Path(__file__).parent / "fixtures" / name
    return json.loads(path.read_text())


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries.

    Every optional field is explicit (and ``_env_file=None``) so exported
    ``UKRIGTR_`` variables cannot change the behaviour under test.
    """
    return UkriGtrSettings(
        _env_file=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
        connect_timeout=None,
        follow_redirects=False,
        rate_limits={},
        user_agent=None,
        mailto=None,
    )
