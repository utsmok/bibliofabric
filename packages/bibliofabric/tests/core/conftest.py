"""Shared fixtures and payload builders for the CORE tests.

Settings are built with every relevant field explicit (and
``_env_file=None``) so the suite never depends on the developer's shell or
``.env``. The variant ``client`` fixtures live in ``tests/_async/conftest.py``
(and its generated ``tests/_sync`` twin).
"""

import json
from pathlib import Path

import pytest

from bibliofabric.core import CoreSettings

BASE_URL = "https://api.core.ac.uk/v3"
FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict:
    """Load a recorded payload from ``tests/fixtures``."""
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture
def settings():
    """Fast, deterministic settings with an explicit test key.

    Every env-readable field is explicit, so exported ``CORE_API_KEY``
    variables cannot change what a test observes.
    """
    return CoreSettings(
        _env_file=None,
        api_key="test-key",
        connect_timeout=None,
        follow_redirects=False,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
        user_agent=None,
        mailto=None,
    )


@pytest.fixture
def keyless_settings():
    """Same deterministic settings, but with no API key."""
    return CoreSettings(
        _env_file=None,
        api_key=None,
        connect_timeout=None,
        follow_redirects=False,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
        user_agent=None,
        mailto=None,
    )
