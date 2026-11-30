"""Shared fixtures and payload builders used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

import json
from pathlib import Path

import pytest

from bibliofabric.dryad import DryadSettings

BASE_URL = "https://datadryad.org/api/v2"
FIXTURES = Path(__file__).parent / "fixtures"

DOI = "doi:10.5061/dryad.7rh4625"
ENCODED_DOI = "doi%3A10.5061%2Fdryad.7rh4625"
VERSION_ID = 93
FILE_ID = 1
DIGEST = "b52af8901f4407b559a42a7273907681"
TOKEN_URL = "https://datadryad.org/oauth/token"


def load_fixture(name: str) -> dict:
    """Load a trimmed real-API payload from ``tests/fixtures``."""
    return json.loads((FIXTURES / name).read_text())


def browse_envelope(items: list[dict], *, page: int = 1, per_page: int = 20) -> dict:
    """A HAL dataset envelope like the ones the browse route answers."""
    body = {
        "_links": {
            "self": {"href": f"/api/v2/datasets?page={page}&per_page={per_page}"},
            "first": {"href": f"/api/v2/datasets?per_page={per_page}"},
            "last": {"href": f"/api/v2/datasets?page=9&per_page={per_page}"},
        },
        "count": len(items),
        "total": 42,
        "_embedded": {"stash:datasets": items},
    }
    if page < 9:
        body["_links"]["next"] = {
            "href": f"/api/v2/datasets?page={page + 1}&per_page={per_page}"
        }
    return body


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries, no credentials."""
    return DryadSettings(
        _env_file=None,
        client_id=None,
        client_secret=None,
        mailto=None,
        user_agent=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )
