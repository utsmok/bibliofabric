"""Shared fixtures and payload builders used by both test variants.

The JSON payloads are written from the published metadata schema and the
route examples of the Jisc developer documentation, not from live API
responses: every Open Policy Finder route needs an API key and no key is
available for this repository. They follow the documented field shapes, so
they prove the models against the contract, not against the wire.

Settings are built with every relevant field explicit (and
``_env_file=None``) so the suite never depends on the developer's shell or
``.env``. The variant ``client`` fixtures live in ``tests/_async/conftest.py``
(and its generated ``tests/_sync`` twin).
"""

import json
from pathlib import Path
from typing import Any

import pytest

from bibliofabric.openpolicyfinder import OpenPolicyFinderSettings

BASE_URL = "https://api.openpolicyfinder.jisc.ac.uk"
KEY = "test-key-123"

FIXTURES = Path(__file__).parent / "fixtures"

FUNDER_ID = 57
POLICY_ID = 3371
PUBLISHER_ID = 456
JOURNAL_ID = 6835
JOURNAL_ISSN = "1097-0142"
REPOSITORY_ID = 1288


def load_fixture(name: str) -> Any:
    """Load a schema-derived payload from ``tests/fixtures``."""
    if not name.endswith(".json"):
        name = f"{name}.json"
    return json.loads((FIXTURES / name).read_text())


def retrieve_page(items: list[dict[str, Any]], **fields: Any) -> dict[str, Any]:
    """One ``/retrieve`` envelope; ``next_search_after`` defaults to exhausted."""
    page: dict[str, Any] = {
        "items": items,
        "next_search_after": "[]",
        "totalHits": len(items),
    }
    page.update(fields)
    return page


def by_id_page(items: list[dict[str, Any]]) -> dict[str, Any]:
    """One ``/retrieve_by_id`` envelope."""
    return {"items": items}


def funder(funder_id: int = FUNDER_ID, **fields: Any) -> dict[str, Any]:
    """A full funder payload that validates against the model."""
    payload: dict[str, Any] = load_fixture("funder")
    payload["id"] = funder_id
    payload["system_metadata"]["id"] = funder_id
    payload.update(fields)
    return payload


def funder_group(group_id: int = 12, **fields: Any) -> dict[str, Any]:
    payload: dict[str, Any] = load_fixture("funder_group")
    payload["id"] = group_id
    payload["system_metadata"]["id"] = group_id
    payload.update(fields)
    return payload


def publisher(publisher_id: int = PUBLISHER_ID, **fields: Any) -> dict[str, Any]:
    payload: dict[str, Any] = load_fixture("publisher")
    payload["id"] = publisher_id
    payload["system_metadata"]["id"] = publisher_id
    payload.update(fields)
    return payload


def policy(policy_id: int = POLICY_ID, **fields: Any) -> dict[str, Any]:
    payload: dict[str, Any] = load_fixture("publisher_policy")
    payload["id"] = policy_id
    payload["system_metadata"]["id"] = policy_id
    payload.update(fields)
    return payload


def publication(journal_id: int = JOURNAL_ID, **fields: Any) -> dict[str, Any]:
    payload: dict[str, Any] = load_fixture("publication")
    payload["id"] = journal_id
    payload["system_metadata"]["id"] = journal_id
    payload.update(fields)
    return payload


def repository(repository_id: int = REPOSITORY_ID, **fields: Any) -> dict[str, Any]:
    payload: dict[str, Any] = load_fixture("repository")
    payload["id"] = repository_id
    payload["system_metadata"]["id"] = repository_id
    payload.update(fields)
    return payload


@pytest.fixture
def settings():
    """Fast, deterministic settings: no throttle, no retries, no credentials."""
    return OpenPolicyFinderSettings(
        _env_file=None,
        api_key=None,
        mailto=None,
        user_agent=None,
        max_requests_per_second=1_000_000.0,
        max_concurrency=5,
        max_retries=0,
        max_retry_wait=0.05,
        timeout=5.0,
    )
