"""Shared fixtures and payload builders used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).

The REST fixtures rebuild the documented DSpace search item schema with
values taken from a real OAI ``xoai`` record, because the REST API gates
datacenter addresses and could not be recorded live. The OAI fixtures are
real responses, trimmed.
"""

import json
from pathlib import Path

import pytest

from bibliofabric.doab import DoabSettings

BASE_URL = "https://directory.doabooks.org/rest"
OAI_ENDPOINT = "https://directory.doabooks.org/oai/request"
FIXTURES = Path(__file__).parent / "fixtures"

ITEM_UUID = "11111111-2222-3333-4444-555555555555"
HANDLE = "20.500.12854/62823"


def load_fixture(name: str) -> dict:
    """Load a fixture payload from ``tests/fixtures``."""
    return json.loads((FIXTURES / name).read_text())


def load_xml(name: str) -> str:
    """Load an XML fixture body from ``tests/fixtures``."""
    return (FIXTURES / name).read_text()


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries, no credentials."""
    return DoabSettings(
        _env_file=None,
        apikey=None,
        mailto=None,
        user_agent=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )
