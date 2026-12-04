"""Shared fixtures and payload builders used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

import json
from pathlib import Path

import pytest

from bibliofabric.openlibrary import OpenLibrarySettings

BASE_URL = "https://openlibrary.org"
FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict:
    """Load a trimmed real-API payload from ``tests/fixtures``."""
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries."""
    return OpenLibrarySettings(
        _env_file=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        rate_limits={"covers": 1_000_000.0},
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )


def search_works_page() -> dict:
    """A trimmed ``/search.json`` answer."""
    return load_fixture("search_works.json")


def entries_page() -> dict:
    """A trimmed ``entries`` list answer (work editions)."""
    return load_fixture("work_editions.json")
