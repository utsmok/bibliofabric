"""Shared fixtures and payload builders used by both test variants.

Settings are built with every relevant field explicit (and ``_env_file=None``)
so the suite never depends on the developer's shell or ``.env``.
"""

import json
from pathlib import Path

import pytest

from bibliofabric.gleif import GleifSettings

BASE_URL = "https://api.gleif.org/api/v1"
FIXTURES = Path(__file__).parent / "fixtures"


def load_fixture(name: str) -> dict:
    """Load a trimmed real-API payload from ``tests/fixtures``."""
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries.

    ``user_agent`` is pinned so the suite never depends on ``GLEIF_*``
    variables in the shell.
    """
    return GleifSettings(
        _env_file=None,
        user_agent="bibliofabric.gleif/0.1.0",
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )


def envelope(records: list, *, page: int = 1, total: int | None = None) -> dict:
    """Build a JSON:API list envelope the way GLEIF sends it."""
    per_page = len(records)
    return {
        "data": records,
        "meta": {
            "goldenCopy": {"publishDate": "2026-11-30T08:00:00Z"},
            "pagination": {
                "currentPage": page,
                "perPage": per_page,
                "from": 1 if records else None,
                "to": per_page if records else None,
                "total": len(records) if total is None else total,
                "lastPage": 1,
            },
        },
        "links": {
            "first": f"{BASE_URL}/lei-records?page%5Bnumber%5D={page}",
            "last": f"{BASE_URL}/lei-records?page%5Bnumber%5D=1",
        },
    }


def lei_record(lei: str = "529900IYQRX2JSSIZA36", **attributes) -> dict:
    """Minimal raw JSON:API LEI record that validates against the model."""
    attributes.setdefault("lei", lei)
    attributes.setdefault(
        "entity",
        {
            "legalName": {"name": "Otto Krahn Holding GmbH", "language": "de"},
            "legalAddress": {"language": "de", "country": "DE", "city": "Hamburg"},
            "status": "ACTIVE",
        },
    )
    attributes.setdefault("registration", {"status": "ISSUED"})
    return {"id": lei, "type": "lei-records", "attributes": attributes}


def plain_resource(resource_id: str, type_name: str, **attributes) -> dict:
    """Minimal raw JSON:API resource record for the code-list families."""
    return {"id": resource_id, "type": type_name, "attributes": attributes}
