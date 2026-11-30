"""Shared fixtures and payload builders used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

import json
from pathlib import Path

import pytest

from bibliofabric.mesh import MeshSettings

BASE_URL = "https://id.nlm.nih.gov/mesh"
FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict:
    """Load a trimmed real-API payload from ``tests/fixtures``."""
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries.

    Every optional field is explicit (and ``_env_file=None``) so exported
    ``MESH_`` variables cannot change the behaviour under test.
    """
    return MeshSettings(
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


def hit(resource: str, label: str, **fields) -> dict:
    """One lookup hit as the lookup routes answer it."""
    record = {"resource": f"http://id.nlm.nih.gov/mesh/{resource}", "label": label}
    record.update(fields)
    return record


def sparql_result(variable: str, values: list[str]) -> dict:
    """Build a SPARQL 1.1 JSON SELECT answer with literal rows."""
    return {
        "head": {"vars": [variable]},
        "results": {
            "bindings": [
                {variable: {"type": "literal", "value": value, "xml:lang": "en"}}
                for value in values
            ]
        },
    }
