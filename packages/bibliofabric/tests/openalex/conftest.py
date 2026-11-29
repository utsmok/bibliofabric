"""Shared fixtures and payload builders used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

import json
from pathlib import Path

import pytest

from bibliofabric.openalex import OpenAlexSettings

BASE_URL = "https://api.openalex.org"
FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict:
    """Load a trimmed real-API payload from ``tests/fixtures``."""
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries.

    Every env-readable field is explicit, so exported ``OPENALEX_*``
    variables cannot change what a test observes.
    """
    return OpenAlexSettings(
        _env_file=None,
        api_key="test-key",
        auth_scheme="query",
        connect_timeout=None,
        follow_redirects=False,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        rate_limits={"semantic": 1.0},
        timeout=5.0,
        user_agent=None,
        mailto=None,
    )


def envelope(results: list, *, count: int = 1, next_cursor: str | None = None) -> dict:
    """Build an OpenAlex list/search envelope."""
    meta: dict = {"count": count}
    if next_cursor is not None:
        meta["next_cursor"] = next_cursor
    return {"meta": meta, "results": results}


def entity(record_id: str) -> dict:
    """Minimal entity record that validates against every entity model."""
    return {"id": f"https://openalex.org/{record_id}", "display_name": record_id}
