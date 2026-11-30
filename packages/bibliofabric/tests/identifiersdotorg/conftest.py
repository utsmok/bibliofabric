"""Shared fixtures and payload builders used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

import json
from pathlib import Path

import pytest

from bibliofabric.identifiersdotorg import IdentifiersDotOrgSettings

RESOLVER_BASE_URL = "https://resolver.api.identifiers.org"
REGISTRY_BASE_URL = "https://registry.api.identifiers.org"
FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict:
    """Load a trimmed real-API payload from ``tests/fixtures``."""
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries, and every
    optional field explicit so exported variables cannot leak in."""
    return IdentifiersDotOrgSettings(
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


def hal_page(
    rel: str, records: list, *, total: int | None = None, page: int = 0
) -> dict:
    """Build a registry HAL page for ``rel`` (``namespaces`` and so on)."""
    body: dict = {"_embedded": {rel: records}, "_links": {}}
    if total is not None:
        body["page"] = {
            "size": len(records),
            "totalElements": total,
            "totalPages": 1,
            "number": page,
        }
    return body
