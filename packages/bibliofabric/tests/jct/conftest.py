"""Shared fixtures and fixture bytes used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

from pathlib import Path

import pytest

from bibliofabric.jct import JctSettings

FIXTURES = Path(__file__).parent / "fixtures"


def load_bytes(name: str) -> bytes:
    """Load a verbatim published-CSV fixture from ``tests/fixtures``."""
    return (FIXTURES / name).read_bytes()


#: The Google Answers redirect target shape; fixtures only, never fetched.
REDIRECT_HOST = "https://fixtures.googleusercontent.com"


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries, redirects on."""
    return JctSettings(
        _env_file=None,
        follow_redirects=True,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )
