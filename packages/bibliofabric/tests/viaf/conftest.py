"""Shared fixtures used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/viaf/_async/conftest.py`` (and its
generated ``tests/_sync`` twin). The XML and JSON fixtures are real API
answers, trimmed to a few records.
"""

from pathlib import Path

import pytest

from bibliofabric.viaf import ViafSettings

BASE_URL = "https://viaf.org/viaf"
FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> str:
    """Load one trimmed live payload from ``tests/viaf/fixtures``."""
    return (FIXTURES / name).read_text()


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries."""
    return ViafSettings(
        _env_file=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )
