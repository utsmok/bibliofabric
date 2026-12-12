"""Shared fixtures and payload builders used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``_async/conftest.py`` (and its generated
``_sync`` twin).
"""

import json
from pathlib import Path

import pytest

from bibliofabric.opentextbooklibrary import OpenTextbookLibrarySettings

BASE_URL = "https://open.umn.edu/opentextbooks"
FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict:
    """Load a trimmed real-API payload from ``fixtures``."""
    return json.loads((FIXTURES / name).read_text())


def load_marc() -> str:
    """Load the trimmed MARC text of textbook 4."""
    return (FIXTURES / "textbook.marc").read_text()


def search_page(records: list, total_count: int | None = None) -> dict:
    """Build a textbook list envelope in the shape of the live API."""
    links: dict = {"self": f"{BASE_URL}/textbooks.json"}
    if total_count is not None:
        links["total_pages"] = max(1, -(-total_count // 10))
        links["total_count"] = total_count
    return {"data": records, "links": links}


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries."""
    return OpenTextbookLibrarySettings(
        _env_file=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )


__all__ = ["BASE_URL", "load_fixture", "load_marc", "search_page"]
