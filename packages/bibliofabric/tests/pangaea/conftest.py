"""Shared fixtures and payload readers used by both test variants.

Settings are built with every field explicit (and ``_env_file=None``) so the
suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

import json
import re
from pathlib import Path

import pytest

from bibliofabric.pangaea import PangaeaSettings

LANDING = "https://doi.pangaea.de/10.1594/PANGAEA.962980"
SEARCH = "https://ws.pangaea.de/es/pangaea/panmd/_search"
OAI = "https://ws.pangaea.de/oai/provider"
OAI_ROUTE = re.compile(r"^https://ws\.pangaea\.de/oai/provider\?")
"""Matches every OAI-PMH request; pytest-httpx compares query strings."""
BINARY_URL = "https://download.pangaea.de/dataset/995426/files/mwr_processed_2025.zip"
FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str):
    """Load a trimmed live payload from ``tests/fixtures`` (JSON or text)."""
    text = (FIXTURES / name).read_text(encoding="utf-8")
    return json.loads(text) if name.endswith(".json") else text


def load_bytes(name: str) -> bytes:
    """Load a binary fixture (a zip) from ``tests/fixtures``."""
    return (FIXTURES / name).read_bytes()


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries, no token."""
    return PangaeaSettings(
        _env_file=None,
        token=None,
        mailto=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )
