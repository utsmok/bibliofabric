"""Variant-specific client fixtures for the reference checker.

Each fixture builds one client with fast, deterministic settings and every
credential field explicit, so the suite ignores the developer's ``.env`` and
any exported environment variables.
"""

import json
from pathlib import Path

import pytest

from bibliofabric.crossref import CrossrefClient, CrossrefSettings
from bibliofabric.doi import DoiClient, DoiSettings
from bibliofabric.openalex import OpenAlexClient, OpenAlexSettings

FIXTURES = Path(__file__).parent.parent / "fixtures"


def fixture(name: str) -> dict:
    """Load a trimmed real-API payload from ``tests/references/fixtures``."""
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture
async def crossref_client():
    settings = CrossrefSettings(
        _env_file=None,
        mailto="tester@example.org",
        plus_token=None,
        user_agent=None,
        connect_timeout=None,
        max_requests_per_second=None,
        rate_limits={},
        max_concurrency=8,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )
    async with CrossrefClient(settings=settings) as client:
        yield client


@pytest.fixture
async def openalex_client():
    settings = OpenAlexSettings(
        _env_file=None,
        api_key="test-key",
        auth_scheme="query",
        connect_timeout=None,
        follow_redirects=False,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        rate_limits={},
        timeout=5.0,
        user_agent=None,
        mailto=None,
    )
    async with OpenAlexClient(settings=settings) as client:
        yield client


@pytest.fixture
async def doi_client():
    settings = DoiSettings(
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
    async with DoiClient(settings=settings) as client:
        yield client
