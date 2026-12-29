"""Shared fixtures and payload builders used by both test variants.

Settings are built with every field explicit (and ``_env_file=None``) so the
suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

import json
import re
from pathlib import Path

import pytest

from bibliofabric.dspace import DspaceSettings

BASE_URL = "https://dspace.test"
"""The installation of the suite; its REST API sits under ``/server/api``."""
API = f"{BASE_URL}/server/api"
PID_FIND = re.compile(rf"^{re.escape(API)}/pid/find\?")
"""Matches every ``pid/find`` request; pytest-httpx compares query strings."""
CDN_ASSET = re.compile(r"^https://cdn\.example\.test/assetstore/")
"""Matches the signed file store URL the content route redirects to."""
FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> str:
    """Return a trimmed live payload (recorded on dspace.mit.edu) on this host."""
    text = (FIXTURES / name).read_text(encoding="utf-8")
    return text.replace("https://dspace.mit.edu", BASE_URL)


def load_json(name: str):
    """Return a trimmed live payload as JSON, on this host."""
    return json.loads(load_fixture(name))


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries."""
    return DspaceSettings(
        _env_file=None,
        base_url=BASE_URL,
        mailto=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
        follow_redirects=False,
    )
