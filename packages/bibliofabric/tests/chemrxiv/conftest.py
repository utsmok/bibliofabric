"""Shared fixtures and payload builders used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``. The variant
``client`` fixtures live in ``tests/_async/conftest.py`` (and its generated
``tests/_sync`` twin).
"""

import json
from pathlib import Path

import pytest

from bibliofabric.chemrxiv import ChemRxivSettings

BASE_URL = "https://chemrxiv.org/engage/chemrxiv/public-api/v1"
FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict:
    """Load a trimmed real-API payload from ``tests/fixtures``."""
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries, and every
    optional field explicit so exported variables cannot leak in."""
    return ChemRxivSettings(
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


def item(record_id: str, **fields) -> dict:
    """Minimal item record that validates against the model."""
    record = {
        "id": record_id,
        "doi": "10.26434/chemrxiv-2024-25hj6",
        "title": f"Item {record_id}",
        "abstract": None,
        "contentType": {"id": "5ce663395846762193c9c430", "name": "Working Paper"},
        "categories": [],
        "subject": None,
        "event": None,
        "status": "PUBLISHED",
        "statusDate": "2024-03-21T15:29:30.317Z",
        "funders": [],
        "authors": [],
        "metrics": None,
        "version": "1",
        "versionRefs": [{"version": "1", "itemId": record_id, "legacyId": None}],
        "submittedDate": None,
        "publishedDate": "2024-03-21T15:29:30.317Z",
        "approvedDate": None,
        "keywords": [],
        "hasCompetingInterests": False,
        "competingInterestsDeclaration": None,
        "gainedEthicsApproval": "NOT_RELEVANT",
        "suppItems": [],
        "asset": None,
        "license": None,
        "webLinks": [],
        "origin": None,
        "termsAcceptance": True,
        "versionNote": None,
        "latestComments": [],
        "commentsCount": 0,
        "isLatestVersion": True,
        "legacyId": None,
    }
    record.update(fields)
    return record


def items_page(records: list[dict], *, total: int | None = None) -> dict:
    """Build a ``/items`` search envelope."""
    return {
        "totalCount": len(records) if total is None else total,
        "itemHits": [{"item": record} for record in records],
    }
